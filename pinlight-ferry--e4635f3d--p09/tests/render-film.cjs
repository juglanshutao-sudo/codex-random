/* Capture the original, unedited performance at 10 distinct pressure states per second. */
const {chromium}=require('playwright');
const {spawn}=require('node:child_process');
const {once}=require('node:events');
const path=require('node:path');
(async()=>{
  const browser=await chromium.launch({executablePath:process.env.CHROMIUM_PATH||'/usr/bin/chromium',args:['--no-sandbox']});
  try{
    const page=await browser.newPage();
    await page.setContent('<canvas id="film"></canvas>');
    for(const script of ['optics.js','score.js'])await page.addScriptTag({path:path.join(__dirname,'..',script)});
    const out=process.argv[2]||'last-ferry.mp4';
    const ff=spawn('ffmpeg',['-hide_banner','-loglevel','error','-y','-f','rawvideo','-pixel_format','rgba','-video_size','512x320','-framerate','10','-i','pipe:0','-an','-c:v','libx264','-pix_fmt','yuv420p','-crf','20','-movflags','+faststart',out],{stdio:['pipe','inherit','inherit']});
    const done=once(ff,'close');
    for(let k=0;k<360;k++){
      const encoded=await page.evaluate(t=>{
        const c=document.querySelector('#film');Optics.paint(c,Score.image(t),Score.lamp(t));
        const bytes=c.getContext('2d').getImageData(0,0,c.width,c.height).data,parts=[];
        for(let i=0;i<bytes.length;i+=16384)parts.push(String.fromCharCode(...bytes.subarray(i,i+16384)));
        return btoa(parts.join(''));
      },k/10);
      if(!ff.stdin.write(Buffer.from(encoded,'base64')))await once(ff.stdin,'drain');
    }
    ff.stdin.end();const [code]=await done;if(code!==0)throw Error('ffmpeg exit '+code);
    console.log('360 frames, 10 fps, 36-second silent film.');
  }finally{await browser.close();}
})().catch(e=>{console.error(e);process.exitCode=1;});
