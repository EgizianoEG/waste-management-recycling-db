const fs=require('fs'), path=require('path'), {chromium}=require('playwright');
const SCRIPTS_DIR=__dirname, DATA_DIR=path.resolve(SCRIPTS_DIR,'../data'), SCREENS_DIR=path.resolve(SCRIPTS_DIR,'../latex/screens');
(async()=>{
const b=await chromium.launch({channel:'msedge'});
try{
const p=await b.newPage({viewport:{width:980,height:800},deviceScaleFactor:2,offline:true});
fs.mkdirSync(SCREENS_DIR,{recursive:true});
for(const [n,r] of Object.entries(JSON.parse(fs.readFileSync(path.join(DATA_DIR,'outputs.json'))))){
for (let offset=0;offset<r.rows.length;offset+=offset===0?4:1000){
const view={...r,offset,rows:r.rows.slice(offset,offset===0?4:undefined)};
await p.setContent('<style>body{margin:0;color:#152f42;font:17px Calibri}header{background:#163b4b;color:white;padding:6px 12px;font-weight:bold}table{width:100%;border-collapse:collapse;margin-bottom:4px}td,th{text-align:left;padding:3px 9px;border:1px solid #c6d6db}th{font: bold 15px Calibri;color:#12594e;background:#e2f1ec}tr:nth-child(odd){background:#f4f7f9}</style><main><header></header></main>');
await p.evaluate(({r,n})=>{
let m=document.querySelector('main');
m.firstChild.textContent='WasteManagementDB    /    rpt_'+n+'.sql     •     '+(r.offset+1)+' to '+(r.offset+r.rows.length)+' of '+r.count+' rows';
let k=r.columns.length>7?Math.ceil(r.columns.length/2):r.columns.length;
for(let j=0;j<r.columns.length;j+=k){
let t=m.appendChild(document.createElement('table'));
for(const [i,row] of [r.columns,...r.rows].entries()){
let tr=t.insertRow();
for(let x of row.slice(j,j+k)){
let cell=tr.appendChild(document.createElement(i?'td':'th'));
cell.textContent=i?(x??'NULL'):x.replaceAll('_',' ');cell.dir='auto'
}
}
}
},{r:view,n});
await p.locator('main').screenshot({path:path.join(SCREENS_DIR,n+(offset?'-rest':'')+'.png')});
}
}
}finally{await b.close()}
})();
