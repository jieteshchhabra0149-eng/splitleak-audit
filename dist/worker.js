'use strict';
importScripts('casefold.js','engine.js');
self.onmessage=({data})=>{try { const report=SplitLeak.auditBytes(new Uint8Array(data.bytes),data.text,data.split,data.label); self.postMessage({report}); }catch(e){self.postMessage({error:e instanceof Error?e.message:'Audit failed.'});}};
