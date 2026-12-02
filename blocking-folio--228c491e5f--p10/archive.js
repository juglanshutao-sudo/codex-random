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
  function draft(db,book){
    return new Promise((resolve,reject)=>{
      const tx=db.transaction('books',book?'readwrite':'readonly');
      const store=tx.objectStore('books');
      const request=book?store.put(book,'current'):store.get('current');
      tx.oncomplete=()=>resolve(request.result);
      tx.onabort=tx.onerror=()=>reject(tx.error||Error('本机存储不可用'));
    });
  }
  return {encode,read,openDraftStore,draft};
})();
