import {readFileSync as read,writeFileSync as write} from 'node:fs';
const get=f=>read(new URL(f,import.meta.url),'utf8');
write(new URL('index.html',import.meta.url),get('index.in.html').replace('/*APP*/',()=>get('model.mjs').replace(/^export /m,'')+'\n'+get('app.js')));
