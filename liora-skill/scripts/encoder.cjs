function startEncoder(kernel, packed) {
 const wasm = new WebAssembly.Instance(new WebAssembly.Module(kernel), {math:{exp:Math.exp}}).exports;
 const ram = wasm.memory.buffer;
 if(packed.length > 21100000) throw new Error('Invalid model size');
 new Uint8Array(ram, wasm.bytes(), packed.length).set(packed);
 if(wasm.init()!==packed.length) throw new Error('Invalid encoder weights');
 const input = new Int32Array(ram,wasm.inputs(),64);
 return ids => {
  input.set(ids);
  const p=wasm.infer(ids.length);
  if(!p) throw new Error('Invalid token sequence');
  return Array.from(new Float32Array(ram,p,11));
 };
}
const fs=require('node:fs'), path=require('node:path');
const read=name=>fs.readFileSync(path.join(__dirname,'..','assets',name));
const encode=startEncoder(read('kernel.wasm'), read('encoder.bin'));
require('node:readline').createInterface({input:process.stdin}).on('line',line=>{
 process.stdout.write(JSON.stringify(encode(JSON.parse(line)))+'\n');
});
