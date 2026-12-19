export function records(doc) {
  if (doc?.schema!=="earthobs.public-guide.v1" || !Array.isArray(doc.entries) ||
      doc.entries.length<1 || doc.entries.length>24) throw Error("Invalid public guide data");
  const ids=new Set();
  for(const row of doc.entries){
    if(typeof row.id!=="string"||!/^[a-z-]{1,48}$/.test(row.id)||ids.has(row.id)||
       typeof row.title!=="string"||!row.title||row.title.length>120||
       typeof row.text!=="string"||!row.text||row.text.length>620||
       !Array.isArray(row.keywords)||!row.keywords.length||row.keywords.length>24||
       row.keywords.some(k=>typeof k!=="string"||!k||k.length>60))throw Error("Invalid public evidence");
    const url=new URL(row.source);
    if(url.protocol!=="https:"||url.username||url.password)throw Error("Unsafe evidence URL");
    ids.add(row.id);
  }
  return doc.entries;
}
const words=text=>(" "+text.toLowerCase().replace(/[^a-z0-9]+/g," ").trim()+" ");
export function exactRank(question, rows){
  const q=words(question);
  return rows.map(row=>({row,score:row.keywords.reduce((acc,term)=>acc+(q.includes(words(term))?term.includes(" ")?3:1:0),0)}))
    .filter(x=>x.score>0).sort((a,b)=>b.score-a.score).slice(0,2).map(x=>x.row);
}
export function semanticRank(vectors,rows,min=0.39){
  if(vectors.length!==rows.length+1||vectors.some(v=>v.length!==384||!v.every(Number.isFinite)))throw Error("Unexpected embedding dimensions");
  const [target,...values]=vectors;
  return rows.map((row,i)=>({row,score:target.reduce((acc,n,j)=>acc+n*values[i][j],0)}))
    .filter(x=>x.score>=min).sort((a,b)=>b.score-a.score).slice(0,2).map(x=>x.row);
}
