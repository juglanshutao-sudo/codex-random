import {choose} from './ai.mjs';
self.onmessage = event => self.postMessage(choose(event.data));
