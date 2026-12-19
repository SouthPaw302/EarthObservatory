import {records,semanticRank} from "./guide-core.mjs";
let engine;
function load(){
  return engine??=(async()=>{
    const {env,pipeline}=await import("/guide-model/vendor/transformers.min.js");
    env.allowRemoteModels=false;
    env.allowLocalModels=true;
    env.localModelPath="/guide-model/local/";
    env.backends.onnx.wasm.wasmPaths="/guide-model/vendor/";
    env.backends.onnx.wasm.numThreads=1;
    env.backends.onnx.wasm.proxy=false;
    return pipeline("feature-extraction","Xenova/all-MiniLM-L6-v2",{device:"wasm",dtype:"q8"});
  })();
}
self.onmessage=async e=>{
  const {question,entries,id}=e.data??{};
  try{
    if(typeof question!=="string"||question.length>240)throw Error("Question too long");
    const rows=records({schema:"earthobs.public-guide.v1",entries});
    const pipe=await load();
    const out=await pipe([question,...rows.map(r=>[r.title,...r.keywords,r.text].join(". "))],{pooling:"mean",normalize:true});
    self.postMessage({id,ids:semanticRank(out.tolist(),rows).map(r=>r.id),backend:"MiniLM"});
  }catch{
    self.postMessage({id,unavailable:true});
  }
};
