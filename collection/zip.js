'use strict';
const crcTable=Uint32Array.from({length:256},(_,i)=>{for(let j=0;j<8;j++)i=(i&1)?0xedb88320^(i>>>1):i>>>1;return i>>>0});
function crc32(bytes){let c=0xffffffff;for(const v of bytes)c=crcTable[(c^v)&255]^(c>>>8);return(c^0xffffffff)>>>0}
function header(bytes,fields){const b=new Uint8Array(bytes),d=new DataView(b.buffer);for(const [i,n,v] of fields){if(n===2)d.setUint16(i,v,true);else d.setUint32(i,v,true)}return b}
async function buildCardZip(cards,signal,progress){const contents=[],central=[],encoder=new TextEncoder();let offset=0,centralLength=0,done=0;
 for(let start=0;start<cards.length;start+=5){const chunk=cards.slice(start,start+5);const loaded=await Promise.all(chunk.map(async c=>{const res=await fetch(c.file,{signal,cache:'reload'});if(!res.ok)throw Error(String(res.status));const data=new Uint8Array(await res.arrayBuffer());if(data[0]!==255||data[1]!==216)throw Error('image');return [c,data]}));
 for(const [c,data] of loaded){const filename=encoder.encode(c.id+'.jpg'),n=data.length,sum=crc32(data),stamp=33;
 const local=header(30,[[0,4,0x04034b50],[4,2,20],[6,2,2048],[12,2,stamp],[14,4,sum],[18,4,n],[22,4,n],[26,2,filename.length]]);
 const listing=header(46,[[0,4,0x02014b50],[4,2,20],[6,2,20],[8,2,2048],[14,2,stamp],[16,4,sum],[20,4,n],[24,4,n],[28,2,filename.length],[42,4,offset]]);
 contents.push(local,filename,data);central.push(listing,filename);offset+=30+filename.length+n;centralLength+=46+filename.length;progress(++done,cards.length)}}
 const end=header(22,[[0,4,0x06054b50],[8,2,cards.length],[10,2,cards.length],[12,4,centralLength],[16,4,offset]]);return new Blob([...contents,...central,end],{type:'application/zip'})}
