const fs=require('fs'),path=require('path'),vm=require('vm');
const [,, html, out]=process.argv;
const src=fs.readFileSync(html,'utf8');
const js=src.slice(src.indexOf('<script>')+8, src.lastIndexOf('</script>'));
const stub=()=>new Proxy(function(){}, {get:(t,k)=>k===Symbol.toPrimitive?()=>'':stub(),apply:()=>stub(),set:()=>true});
const ctx={console,document:stub(),window:{},localStorage:{getItem:()=>null,setItem(){},removeItem(){}},navigator:{},setTimeout,Blob:class{},URL:{createObjectURL(){}},TextEncoder,TextDecoder};
ctx.window=ctx; vm.createContext(ctx);
vm.runInContext(js+';globalThis.__files=getEffectiveFiles();',ctx);
for(const f of ctx.__files){const p=path.join(out,f.path);fs.mkdirSync(path.dirname(p),{recursive:true});fs.writeFileSync(p,f.content,{mode:f.executable?0o755:0o644});console.log(f.path)}
