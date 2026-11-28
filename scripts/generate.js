const fs=require('fs'),path=require('path'),vm=require('vm');
// uso: node generate.js [destino=.]   (genera la fábrica en el repo destino; HTML = el de esta skill)
const html=path.join(__dirname,'..','agentic_software_factory_skill_builder_v4.html');
const out=path.resolve(process.argv[2]||'.');
const src=fs.readFileSync(html,'utf8');
const js=src.slice(src.indexOf('<script>')+8, src.lastIndexOf('</script>'));
const stub=()=>new Proxy(function(){}, {get:(t,k)=>k===Symbol.toPrimitive?()=>'':stub(),apply:()=>stub(),set:()=>true});
const ctx={console,document:stub(),window:{},localStorage:{getItem:()=>null,setItem(){},removeItem(){}},navigator:{},setTimeout,Blob:class{},URL:{createObjectURL(){}},TextEncoder,TextDecoder};
ctx.window=ctx; vm.createContext(ctx);
vm.runInContext(js+';globalThis.__files=getEffectiveFiles();',ctx);
for(const f of ctx.__files){const p=path.join(out,f.path);fs.mkdirSync(path.dirname(p),{recursive:true});fs.writeFileSync(p,f.content,{mode:f.executable?0o755:0o644});console.log(f.path)}
