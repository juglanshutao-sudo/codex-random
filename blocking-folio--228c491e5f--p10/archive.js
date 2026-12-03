'use strict';
// A maximum standard book has 20 × 512 marks. Each UTF-16 code unit needs at
// most six UTF-8 bytes when escaped in JSON. Even worst-case names, numbers
// and cues fit in 32 MiB when written compactly. Check the actual bytes too
// so open-format extension fields can round-trip under the same policy.
const Archive=(()=>{
  const limit=32*1024*1024;
  function checkSize(bytes){
    if(bytes>limit)throw Error('项目文件超过 32 MiB');
  }
  function encode(book){
    const json=JSON.stringify(book);
    checkSize(new Blob([json]).size);
    return json;
  }
  async function read(file){
    checkSize(file.size);
    const book=Folio.validate(JSON.parse(await file.text()));
    encode(book);
    return book;
  }
  function openDraftStore(){
    return new Promise((resolve,reject)=>{
      const req=indexedDB.open('blocking-folio-drafts',1);
      req.onupgradeneeded=()=>req.result.createObjectStore('books');
      req.onsuccess=()=>resolve(req.result);
      req.onerror=()=>reject(req.error);
      req.onblocked=()=>reject(Error('本机草稿数据库被占用'));
    });
  }
  const headKey='current-with-revision';
  const legacyKey='blocking-folio-draft-v1';
  function nextRevision(){
    return Array.from(crypto.getRandomValues(new Uint32Array(4)),n=>n.toString(16).padStart(8,'0')).join('');
  }
  function request(req){
    return new Promise((resolve,reject)=>{
      req.onsuccess=()=>resolve(req.result);
      req.onerror=()=>reject(req.error);
    });
  }
  async function withStore(db,work){
    const tx=db.transaction('books','readwrite');
    const done=new Promise((resolve,reject)=>{
      tx.oncomplete=resolve;
      tx.onabort=()=>reject(tx.error||Error('草稿事务未完成'));
    });
    async function run(){
      try{return await work(tx.objectStore('books'))}
      catch(err){try{tx.abort()}catch{} throw err}
    }
    const [result]=await Promise.all([run(),done]);
    return result;
  }
  async function loadDraft(db){
    let migratedText=null;
    const head=await withStore(db,async store=>{
      const current=await request(store.get(headKey));
      if(current){
        if(typeof current.revision!=='string'||!current.revision)throw Error('草稿版本无效');
        Folio.validate(current.book);
        return current;
      }
      let old=await request(store.get('current'));
      if(!old){
        try{migratedText=localStorage.getItem(legacyKey)}catch{}
        if(migratedText)old=JSON.parse(migratedText);
      }
      if(!old)return {revision:null,book:null};
      const migrated={revision:nextRevision(),book:Folio.validate(old)};
      await request(store.put(migrated,headKey));
      if(!migratedText)await request(store.delete('current'));
      return migrated;
    });
    if(migratedText){
      try{if(localStorage.getItem(legacyKey)===migratedText)localStorage.removeItem(legacyKey)}catch{}
    }
    return head;
  }
  function saveDraft(db,expected,book){
    return withStore(db,async store=>{
      const current=await request(store.get(headKey));
      if((current?.revision??null)!==expected)return {conflict:true};
      const revision=nextRevision();
      await request(store.put({revision,book},headKey));
      return {revision};
    });
  }
  return {encode,read,openDraftStore,loadDraft,saveDraft};
})();
