// Model/runtime pins from NeuralMesh a5fc44a, browser asset packing profile.
import fs from "node:fs/promises";
import path from "node:path";
import {createHash} from "node:crypto";
import assert from "node:assert/strict";

const repo="Xenova/all-MiniLM-L6-v2",rev="751bff37182d3f1213fa05d7196b954e230abad9";
const weights="onnx/model_quantized.onnx",hash="afdb6f1a0e45b715d0bb9b11772f032c399babd23bfc31fed1c170afc848bdb1";
const root="web/guide-model",out=root+".pending",dist=process.argv[2];
const sha=b=>createHash("sha256").update(b).digest("hex");
assert(dist,"Path to pinned Transformers.js dist required");
await fs.rm(out,{recursive:true,force:true});
try{
  const vendor=path.join(out,"vendor");
  await fs.mkdir(vendor,{recursive:true});
  const files=(await fs.readdir(dist)).filter(x=>x==="transformers.min.js"||/^ort-wasm.*\.(mjs|wasm)$/.test(x));
  assert(files.includes("transformers.min.js")&&files.some(x=>x.endsWith(".wasm"))&&files.some(x=>x.endsWith(".mjs")));
  for(const file of files)await fs.copyFile(path.join(dist,file),path.join(vendor,file));
  await fs.copyFile(path.join(dist,"../LICENSE"),path.join(vendor,"LICENSE"));
  const model=path.join(out,"local",repo);
  const manifest={repo,revision:rev,source:"https://huggingface.co/"+repo+"/tree/"+rev,license:"Apache-2.0",files:{}};
  for(const name of ["config.json","tokenizer.json","tokenizer_config.json","special_tokens_map.json",weights]){
    const url="https://huggingface.co/"+repo+"/resolve/"+rev+"/"+name;
    const response=await fetch(url,{signal:AbortSignal.timeout(120000)});
    assert(response.ok,"Pinned model asset missing: "+name);
    const max=name===weights?22972370:2000000;
    if(Number(response.headers.get("content-length"))>max)throw Error("Oversized model asset");
    const parts=[];let size=0;
    for await(const chunk of response.body){size+=chunk.length;assert(size<=max,"Oversized model asset");parts.push(chunk);}
    const bytes=Buffer.concat(parts);assert(bytes.length>0);
    if(name===weights){assert.equal(bytes.length,max);assert.equal(sha(bytes),hash);}
    else JSON.parse(bytes.toString("utf8"));
    const target=path.join(model,name);
    await fs.mkdir(path.dirname(target),{recursive:true});
    await fs.writeFile(target,bytes);
    manifest.files[name]={sha256:sha(bytes),bytes:bytes.length};
  }
  await fs.writeFile(path.join(out,"manifest.json"),JSON.stringify(manifest)+"\n");
  await fs.rm(root,{recursive:true,force:true});
  await fs.rename(out,root);
}finally{await fs.rm(out,{recursive:true,force:true});}
