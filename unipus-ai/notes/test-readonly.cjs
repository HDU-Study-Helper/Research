const {chromium}=require('../live/node_modules/playwright');
const fs=require('node:fs');const path=require('node:path');
(async()=>{
 const dir=path.resolve(__dirname,'../live');
 const browser=await chromium.launch({headless:true,args:['--no-sandbox']});
 const ctx=await browser.newContext({storageState:path.join(dir,'session-state.json')});
 const cookies=await ctx.cookies();
 const state=JSON.parse(fs.readFileSync(path.join(dir,'session-state.json'),'utf8'));
 let jwt=cookies.find(c=>c.name==='jwt')?.value;
 if(!jwt) for(const origin of state.origins||[]) for(const item of origin.localStorage||[]) if(/jwt|token/i.test(item.name)&&/^[\w-]+\.[\w-]+\.[\w-]+$/.test(item.value)) jwt=item.value;
 const headers=jwt?{authorization:jwt}:{};
 const results=[];let resources=[];
 for(const p of ['/api/cmgt/course/getCourseListByStudent','/api/cmgt/course/getHomeCourseListByStudent','/api/cmgt/course/my/bookshelf']){
  const r=await ctx.request.get('https://uai.unipus.cn'+p,{headers,timeout:30000});
  let j;try{j=await r.json()}catch{}
  const courses=j?.value?.courseList;
  if(Array.isArray(courses))for(const c of courses)for(const res of c.courseResourceList||[])resources.push(res);
  const groups=j?.value?.groups;
  results.push({path:p,http_status:r.status(),business_code:j?.code,success:j?.success,course_count:Array.isArray(courses)?courses.length:undefined,resource_count:Array.isArray(courses)?courses.reduce((a,c)=>a+(c.courseResourceList||[]).length,0):undefined,groups:groups?Object.fromEntries(Object.entries(groups).map(([k,v])=>[k,Array.isArray(v)?v.length:null])):undefined,response_keys:j?Object.keys(j):[],value_keys:j?.value&&typeof j.value==='object'?Object.keys(j.value):[]});
 }
 const seen=new Set();
 for(const res of resources){
  if(seen.has(String(res.id)))continue;seen.add(String(res.id));
  if(res.instanceId){
   const cp='/course/api/course/'+res.instanceId+'/default';
   const cr=await ctx.request.get('https://ucontent.unipus.cn'+cp,{headers,timeout:30000});
   let cj;try{cj=await cr.json()}catch{}
   let tree=cj?.course;try{if(typeof tree==='string')tree=JSON.parse(tree)}catch{}
   let nodes=0;const roles={};const walk=x=>{if(!x||typeof x!=='object')return;if(Array.isArray(x)){x.forEach(walk);return;}if(x.role){nodes++;roles[x.role]=(roles[x.role]||0)+1;}for(const [k,v]of Object.entries(x))if(k==='units'||k==='children')walk(v);};walk(tree);
   results.push({path:'/course/api/course/{instanceId}/default',http_status:cr.status(),business_code:cj?.code,response_keys:cj?Object.keys(cj):[],parsed_course_tree:!!tree&&typeof tree==='object',node_count:nodes,roles});
  }
  if(res.strategyId==null||res.id==null)continue;
  const p='/api/tla/courseStudyStrategy/detail';
  const r=await ctx.request.post('https://uai.unipus.cn'+p,{headers,data:{id:res.strategyId,courseResourceId:String(res.id)},timeout:30000});
  let j;try{j=await r.json()}catch{}
  const units=j?.value?.courseUnitStrategyList;
  results.push({path:p,http_status:r.status(),business_code:j?.code,success:j?.success,unit_count:Array.isArray(units)?units.length:undefined,required_task_count:Array.isArray(units)?units.reduce((a,u)=>a+(u.requiredTask||[]).length,0):undefined,units_with_start_time:Array.isArray(units)?units.filter(u=>u.studyStartTime!=null).length:undefined,units_with_end_time:Array.isArray(units)?units.filter(u=>u.studyEndTime!=null).length:undefined,value_keys:j?.value&&typeof j.value==='object'?Object.keys(j.value):[]});
 }
 const report={tested_at:new Date().toISOString(),authenticated_state_present:true,authorization_header_available:!!jwt,results};
 fs.writeFileSync(path.join(dir,'readonly-results.json'),JSON.stringify(report,null,2));
 console.log(JSON.stringify(report,null,2));await browser.close();
})().catch(e=>{console.error(e.message);process.exitCode=1});
