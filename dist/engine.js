(function(root){
'use strict';
const SPLITS=['train','validation','test'], MAX_BYTES=16*1024*1024, MAX_ROWS=100000, MAX_FIELD=32768;
const WS=/[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+/gu;
const trim=s=>s.replace(/^[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+|[\u0009-\u000d\u001c-\u0020\u0085\u00a0\u1680\u2000-\u200a\u2028\u2029\u202f\u205f\u3000]+$/gu,'');
const normalize=s=>trim(Array.from(s.normalize('NFKC'),c=>Object.hasOwn(root.CASEFOLD,c)?root.CASEFOLD[c]:c).join('').replace(WS,' '));
const fail=m=>{throw new Error(m)};
// A cross-split disagreement needs at most one representative label and a
// marker for multiple distinct labels, not a set of every label.
const MULTIPLE_LABELS=Symbol('multiple distinct labels');
function* records(text){
  let row=[],field='',quoted=false,closed=false,start=true,count=0,any=false;
  const append=c=>{field+=c;if(++count>MAX_FIELD)fail('CSV field exceeds 32,768 characters.');};
  const finish=()=>{row.push(field);field='';count=0;start=true;closed=false;};
  for(let i=0;i<text.length;){
    const cp=text.codePointAt(i),c=String.fromCodePoint(cp);i+=c.length;
    if(quoted){if(c==='"'){if(text[i]==='"'){append('"');i++;}else{quoted=false;closed=true;}}else append(c);continue;}
    if(c===','){finish();any=true;continue;}
    if(c==='\r'||c==='\n'){if(c==='\r'&&text[i]==='\n')i++;if(any||row.length||field.length||closed)finish();yield row;row=[];field='';count=0;start=true;closed=false;any=false;continue;}
    if(closed)fail('Malformed CSV after quoted field.');
    if(start&&c==='"'){quoted=true;start=false;any=true;continue;}
    append(c);start=false;any=true;
  }
  if(quoted)fail('Unclosed quoted CSV field.');
  if(any||row.length||field.length||closed){finish();yield row;}
}
function auditBytes(bytes,textColumn='text',splitColumn='split',labelColumn=null){
  if(!(bytes instanceof Uint8Array)||bytes.byteLength>MAX_BYTES)fail('Input must be a CSV no larger than 16 MiB.');
  let text;try{text=new TextDecoder('utf-8',{fatal:true}).decode(bytes);}catch(e){fail('CSV must be well-formed UTF-8.');}
  const required=[textColumn,splitColumn,...(labelColumn!==null?[labelColumn]:[])];
  if(new Set(required).size!==required.length)fail('Specify distinct columns.');
  const rows=records(text),head=rows.next().value;
  if(!head||!head.length||head.some(h=>!trim(h)||h.includes('\0'))||new Set(head).size!==head.length)fail('CSV needs unique nonempty header names.');
  if(required.some(n=>!head.includes(n)))fail('A required column is absent.');
  const [ti,si,li]=required.map(n=>head.indexOf(n));
  const data=Object.fromEntries(SPLITS.map(s=>[s,{entries:new Map(),rows:0,blanks:0,nonempty:0,labels:0}]));
  let total=0;
  for(const row of rows){
    if(++total>MAX_ROWS)fail('CSV exceeds 100,000 data rows.');
    if(row.length!==head.length)fail('CSV contains a row with the wrong field count.');
    if(row.some(c=>c.includes('\0')))fail('CSV contains a NUL character.');
    let s=trim(row[si]).toLowerCase();if(s==='dev')s='validation';
    if(!Object.hasOwn(data,s))fail('Split must be train, validation (or dev), or test.');
    const d=data[s];d.rows++;const label=li===undefined?'':trim(row[li]);if(label)d.labels++;
    let k=normalize(row[ti]);if(!k){d.blanks++;continue;}d.nonempty++;
    if(!d.entries.has(k))d.entries.set(k,null);
    if(label){const previous=d.entries.get(k);
      if(previous===null)d.entries.set(k,label);
      else if(previous!==label&&previous!==MULTIPLE_LABELS)d.entries.set(k,MULTIPLE_LABELS);
    }
  }
  const splits={},pairs={},sharedGlobal=new Set(),conflictGlobal=new Set();
  for(const s of SPLITS){const d=data[s];splits[s]={rows:d.rows,blank_text_rows:d.blanks,nonempty_text_rows:d.nonempty,unique_normalized_texts:d.entries.size,repeated_nonempty_rows:d.nonempty-d.entries.size,nonblank_label_rows:labelColumn===null?null:d.labels};}
  for(let i=0;i<SPLITS.length;i++)for(let j=i+1;j<SPLITS.length;j++){
    const a=SPLITS[i],b=SPLITS[j],am=data[a].entries,bm=data[b].entries;let shared=0,conflicts=0;
    for(const [k,al] of am){if(!bm.has(k))continue;shared++;sharedGlobal.add(k);const bl=bm.get(k);
      if(al!==null&&bl!==null&&(al===MULTIPLE_LABELS||bl===MULTIPLE_LABELS||al!==bl)){conflicts++;conflictGlobal.add(k);}}
    pairs[`${a}__${b}`]={shared_unique_texts:shared,shared_texts_with_cross_split_label_disagreement:labelColumn===null?null:conflicts};}
  return {schema_version:1,normalization:'NFKC + casefold + whitespace collapse',total_rows:total,labels_checked:labelColumn!==null,splits,pairs,unique_texts_shared_across_splits:sharedGlobal.size,unique_shared_texts_with_cross_split_label_disagreement:labelColumn===null?null:conflictGlobal.size};
}
root.SplitLeak={auditBytes,normalize,MAX_BYTES};
})(typeof self!=='undefined'?self:globalThis);
