import {test} from 'node:test';
import assert from 'node:assert/strict';
import {requestJson, ApiError} from '../src/api.ts';

test('proxy HTML errors become safe actionable errors with request correlation', async()=>{
 const original=globalThis.fetch;
 globalThis.fetch=async()=>new Response('<html>proxy failure private detail</html>',{status:502,headers:{'X-Request-ID':'synthetic-id'}});
 try { await assert.rejects(requestJson('/shop/a'),e=>e instanceof ApiError && e.requestId==='synthetic-id' && /unexpected response/.test(e.message) && !e.message.includes('private detail')); }
 finally {globalThis.fetch=original;}
});

test('throttling exposes retry time and never automatically repeats an AI request',async()=>{
 const original=globalThis.fetch;let calls=0;
 globalThis.fetch=async()=>{calls++;return new Response('{"detail":"limited"}',{status:429,headers:{'Retry-After':'59','X-Request-ID':'rate-id'}});};
 try {await assert.rejects(requestJson('/shop/a/assist','POST',{message:'Help me'}),e=>e.retryAfter===59 && e.requestId==='rate-id' && /59 seconds/.test(e.message));assert.equal(calls,1);}
 finally {globalThis.fetch=original;}
});

test('stalled requests terminate with a friendly timeout and no retry',async()=>{
 const original=globalThis.fetch;let calls=0;
 globalThis.fetch=async(_url,{signal})=>{calls++;return new Promise((_resolve,reject)=>signal.addEventListener('abort',()=>reject(new DOMException('aborted','AbortError'))));};
 try {await assert.rejects(requestJson('/shop/a/assist','POST',{},'',10),/timed out/);assert.equal(calls,1);}
 finally {globalThis.fetch=original;}
});

test('workspace-required errors retain the onboarding signal',async()=>{
 const original=globalThis.fetch;
 globalThis.fetch=async()=>new Response('{"detail":"Create a workspace"}',{status:403,headers:{'X-Workspace-Required':'1'}});
 try {await assert.rejects(requestJson('/workspace'),e=>e.workspaceRequired && e.message==='Create a workspace');}
 finally {globalThis.fetch=original;}
});
