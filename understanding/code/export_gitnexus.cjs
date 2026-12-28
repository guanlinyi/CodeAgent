const l=require('@ladybugdb/core'),fs=require('fs'),base=process.argv[2],out=process.argv[3];
const db=new l.Database(base+'/.gitnexus/lbug',512*1024*1024,true,true),cn=new l.Connection(db,2);
const queries={
files:'MATCH (f:File) RETURN f.filePath AS path',
functions:'MATCH (a:Function) RETURN a.id AS id,a.filePath AS path,a.name AS name,a.startLine AS line',
calls:"MATCH (a:Function)-[r:CodeRelation]->(b:Function) WHERE r.type='CALLS' RETURN a.id AS src,b.id AS dst",
members:"MATCH (a:Function)-[r:CodeRelation]->(b:Community) WHERE r.type='MEMBER_OF' RETURN a.id AS id,b.id AS cid",
clusters:'MATCH (a:Community) RETURN a.id AS id,a.heuristicLabel AS name,a.symbolCount AS n',
flows:'MATCH (a:Process) RETURN a.id AS id,a.heuristicLabel AS name,a.stepCount AS n,a.entryPointId AS entry,a.terminalId AS terminal',
steps:"MATCH (a:Function)-[r:CodeRelation]->(b:Process) WHERE r.type='STEP_IN_PROCESS' RETURN a.id AS id,b.id AS pid,r.step AS pos",
edges:'MATCH ()-[r:CodeRelation]->() RETURN r.type AS kind, count(*) AS n'
};
(async()=>{fs.mkdirSync(out,{recursive:true});for(let [key,q] of Object.entries(queries)){
try{let rows=await(await cn.query(q)).getAll();fs.writeFileSync(out+'/'+key+'.json',JSON.stringify(rows,(_,v)=>typeof v=='bigint'?Number(v):v));console.log(key,rows.length)}catch(e){console.log(key,e.message)}}
await cn.close();await db.close()})()
