const VERSIONS=[
  {key:'original',name:'最初原图',root:'mishan-quote-cards-original'},
  {key:'base',name:'新版成品',root:'mishan-quote-cards'},
  {key:'natural',name:'自然光版',root:'mishan-quote-cards-natural-light'},
  {key:'luminous',name:'晨光 V4',root:'mishan-quote-cards-luminous'},
  {key:'botanical',name:'明亮植物版',root:'mishan-quote-cards-botanical-light'}
];
const CASES=[
  {id:'内在拥抱_053',title:'短句与留白',prompt:'看照片里的光、主体、留白和一句话的分量。'},
  {id:'内在拥抱_059',title:'小扎喜欢的明亮方向',prompt:'看蓝天花木、宋体字形、重点词和二维码的位置。'},
  {id:'由心咨询_065',title:'长文的阅读感',prompt:'看全文保留时的字号、断行、行距和背景安静程度。'}
];
const AREAS=['照片光感','色彩温度','画面主体','文字留白','正文字号','字体气质','断行行距','重点词颜色','出处层级','二维码位置'];
const state={step:0,reviewer:new URLSearchParams(location.search).get('reviewer')||'',reviews:CASES.map(c=>({id:c.id,best:'',worst:'',areas:[],change:''})),overall:{light:'',color:'',type:'',space:'',subjects:[],keep:'',avoid:''}};
const $=id=>document.getElementById(id);
const escapeHtml=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const vn=key=>VERSIONS.find(v=>v.key===key)?.name||key;
const imageUrl=(root,id)=>`https://kaiyuyang1989.github.io/${root}/%E5%8D%A1%E7%89%87/${encodeURIComponent(id)}.jpg`;

function render(){
  const step=state.step;
  $('stepLabel').textContent=step===0?'填写评审代号':step<=3?`样例 ${step} · ${CASES[step-1].title}`:step===4?'整套视觉方向':'反馈已整理';
  $('stepCount').textContent=step===5?'完成':`${step+1} / 5`;
  $('progressBar').style.width=`${Math.min(step+1,5)*20}%`;
  $('formError').hidden=true;
  $('backButton').hidden=step===0||step===5;
  $('nextButton').hidden=step===5;
  $('nextButton').textContent=step===0?'开始反馈':step===4?'生成反馈包':'下一张';
  if(step===0)renderIdentity();else if(step<=3)renderCase(step-1);else if(step===4)renderOverall();else renderResult();
}
function renderIdentity(){
  $('stepContent').innerHTML=`<div class="step"><h2>先留一个代号</h2><p class="step-intro">三位评审分别完成一次。写名字或 A/B/C 都可以，方便把共同点与分歧分开看。</p><label class="field"><span>你的名字或代号</span><input id="reviewerInput" maxlength="40" autocomplete="name" placeholder="例如：小扎 / 评审B" value="${escapeHtml(state.reviewer)}"></label><p class="help">接下来每张卡只做三件事：选最接近的版本、选最需要改的版本、写一句具体改法。</p></div>`;
  $('reviewerInput').addEventListener('input',e=>state.reviewer=e.target.value);
}
function renderCase(index){
  const c=CASES[index],r=state.reviews[index];
  $('stepContent').innerHTML=`<div class="step"><div class="case-intro"><span class="case-number">${index+1}</span><div><h2>${c.title}</h2><p>${c.id} · ${c.prompt}</p></div></div><p class="step-intro">在下面五版中各选一张“最接近想要”和“最需要改”的画面。可以点开图看原尺寸。</p><div class="version-grid">${VERSIONS.map(v=>`<div class="version-card"><a href="${imageUrl(v.root,c.id)}" target="_blank" rel="noopener noreferrer" aria-label="打开 ${c.id} ${v.name} 原图"><img src="${imageUrl(v.root,c.id)}" alt="${c.id} · ${v.name}" loading="${index===0?'eager':'lazy'}" decoding="async"></a><div class="version-name">${v.name}</div><div class="version-actions"><button type="button" data-kind="best" data-version="${v.key}" class="${r.best===v.key?'selected-best':''}">最接近</button><button type="button" data-kind="worst" data-version="${v.key}" class="${r.worst===v.key?'selected-worst':''}">需调整</button></div></div>`).join('')}</div><p class="question-title">最需要调整的画面，主要改哪里？选 1–2 项。</p><div class="area-grid">${AREAS.map(a=>`<label><input type="checkbox" value="${a}" ${r.areas.includes(a)?'checked':''}>${a}</label>`).join('')}</div><p class="question-title">用一句话说出改法</p><label class="field"><span>具体到可以动手修改</span><textarea id="changeInput" maxlength="220" placeholder="例如：照片换成更明亮的蓝色花木，正文移到右侧安静处。">${escapeHtml(r.change)}</textarea></label><p class="help">写“更好看”不够具体；指出哪张图、哪个区域和希望怎样变，会更有用。</p></div>`;
  $('stepContent').querySelectorAll('[data-kind]').forEach(b=>b.addEventListener('click',()=>{
    const kind=b.dataset.kind,key=b.dataset.version;r[kind]=r[kind]===key?'':key;
    if(kind==='best'&&r.worst===key)r.worst='';if(kind==='worst'&&r.best===key)r.best='';
    $('stepContent').querySelectorAll('[data-kind]').forEach(x=>{x.classList.toggle('selected-best',x.dataset.kind==='best'&&r.best===x.dataset.version);x.classList.toggle('selected-worst',x.dataset.kind==='worst'&&r.worst===x.dataset.version)});
  }));
  $('stepContent').querySelectorAll('.area-grid input').forEach(input=>input.addEventListener('change',()=>{
    r.areas=[...$('stepContent').querySelectorAll('.area-grid input:checked')].map(x=>x.value);
    if(r.areas.length>2){input.checked=false;r.areas=[...$('stepContent').querySelectorAll('.area-grid input:checked')].map(x=>x.value)}
  }));
  $('changeInput').addEventListener('input',e=>r.change=e.target.value);
}
function choice(name,options,value){return `<div class="choice-grid">${options.map(o=>`<label><input type="radio" name="${name}" value="${o}" ${value===o?'checked':''}>${o}</label>`).join('')}</div>`}
function renderOverall(){
  const o=state.overall;
  $('stepContent').innerHTML=`<div class="step"><h2>整套卡片，希望呈现什么气质？</h2><p class="step-intro">最后用几个选择说清全套方向。不同人可以有不同答案，我们会把分歧留下来讨论。</p><div class="preference-block"><h3>光感</h3>${choice('light',['明亮通透','柔和适中','少量暗调'],o.light)}</div><div class="preference-block"><h3>色温</h3>${choice('color',['偏暖','偏冷','随句子变化'],o.color)}</div><div class="preference-block"><h3>正文与字号</h3>${choice('type',['更大更舒展','维持现状','按长短灵活调整'],o.type)}</div><div class="preference-block"><h3>画面留白</h3>${choice('space',['更多留白','维持现状','画面更饱满'],o.space)}</div><div class="preference-block"><h3>希望多出现的摄影题材（可多选）</h3><div class="choice-grid">${['花草','山海','森林','人物','建筑','动物','多样交替'].map(s=>`<label><input type="checkbox" name="subjects" value="${s}" ${o.subjects.includes(s)?'checked':''}>${s}</label>`).join('')}</div></div><label class="field"><span>全套必须保留的地方</span><textarea id="keepInput" maxlength="220" placeholder="例如：保留蓝色花朵的通透光感和清楚的宋体。">${escapeHtml(o.keep)}</textarea></label><label class="field"><span>全套必须避免的地方</span><textarea id="avoidInput" maxlength="220" placeholder="例如：不要把照片压暗成脏灰，也不要让枝叶穿过文字。">${escapeHtml(o.avoid)}</textarea></label></div>`;
  $('stepContent').querySelectorAll('input[type=radio]').forEach(el=>el.addEventListener('change',e=>o[e.target.name]=e.target.value));
  $('stepContent').querySelectorAll('input[name=subjects]').forEach(el=>el.addEventListener('change',()=>o.subjects=[...$('stepContent').querySelectorAll('input[name=subjects]:checked')].map(x=>x.value)));
  $('keepInput').addEventListener('input',e=>o.keep=e.target.value);$('avoidInput').addEventListener('input',e=>o.avoid=e.target.value);
}
function validate(){
  if(state.step===0&&!state.reviewer.trim())return '请先填写名字或代号。';
  if(state.step>=1&&state.step<=3){const r=state.reviews[state.step-1];if(!r.best||!r.worst)return '请选出最接近想要和最需要调整的两个版本。';if(!r.areas.length)return '请点出最需要改的区域。';if(r.change.trim().length<4)return '请写一句具体改法，至少四个字。'}
  if(state.step===4){const o=state.overall;if(!o.light||!o.color||!o.type||!o.space)return '请选完光感、色温、字号和留白方向。';if(o.keep.trim().length<4||o.avoid.trim().length<4)return '请各写一句必须保留和必须避免的地方。'}
  return '';
}
function feedbackData(){return {format:'mishan-card-aesthetic-feedback',version:1,reviewer:state.reviewer.trim(),createdAt:new Date().toISOString(),cases:state.reviews.map(r=>({cardId:r.id,preferredVersion:r.best,avoidVersion:r.worst,focusAreas:r.areas,requestedChange:r.change.trim()})),overall:{...state.overall,keep:state.overall.keep.trim(),avoid:state.overall.avoid.trim()}}}
function feedbackText(){
  const d=feedbackData(),o=d.overall;
  return `米杉金句卡片｜审美反馈（${d.reviewer}）\n填写时间：${new Date(d.createdAt).toLocaleString('zh-CN')}\n\n${d.cases.map((r,i)=>`${i+1}. ${r.cardId}：最接近「${vn(r.preferredVersion)}」；最需要调整「${vn(r.avoidVersion)}」\n   重点区域：${r.focusAreas.join('、')}\n   具体改法：${r.requestedChange}`).join('\n\n')}\n\n整套方向：光感 ${o.light}；色温 ${o.color}；正文 ${o.type}；留白 ${o.space}；题材 ${o.subjects.join('、')||'未选择'}。\n必须保留：${o.keep}\n必须避免：${o.avoid}\n\n--- 机器可读反馈 ---\n${JSON.stringify(d,null,2)}`;
}
function renderResult(){
  $('stepContent').innerHTML=`<div class="step"><h2>这份反馈已经说得足够具体。</h2><p class="step-intro">请复制反馈包交给小扎。三份都收到后，Codex 会把共同要求与不同意见并排整理，再用几张样卡验证。</p><div id="resultText" class="result-box"></div><div class="result-actions"><button id="copyResult" type="button">复制反馈包</button><button id="downloadResult" type="button">下载 JSON 备份</button><button id="restart" type="button">重新填写</button></div><p class="help">本页没有自动提交功能；离开页面前请复制或下载。</p></div>`;
  $('resultText').textContent=feedbackText();
  $('copyResult').addEventListener('click',async()=>{try{await navigator.clipboard.writeText(feedbackText());$('copyResult').textContent='已复制，可交给小扎'}catch{$('copyResult').textContent='复制失败，请手动选中上方文字'}});
  $('downloadResult').addEventListener('click',()=>{const data=JSON.stringify(feedbackData(),null,2);const url=URL.createObjectURL(new Blob([data],{type:'application/json;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download=`米杉卡片审美反馈_${state.reviewer.trim().replace(/[^\w\u4e00-\u9fa5-]/g,'_')}.json`;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)});
  $('restart').addEventListener('click',()=>{state.step=0;state.reviews=CASES.map(c=>({id:c.id,best:'',worst:'',areas:[],change:''}));state.overall={light:'',color:'',type:'',space:'',subjects:[],keep:'',avoid:''};render()});
}
$('nextButton').addEventListener('click',()=>{const error=validate();if(error){$('formError').textContent=error;$('formError').hidden=false;return}state.step=Math.min(5,state.step+1);render();window.scrollTo({top:document.querySelector('.workbench').offsetTop-90,behavior:'smooth'})});
$('backButton').addEventListener('click',()=>{state.step=Math.max(0,state.step-1);render();window.scrollTo({top:document.querySelector('.workbench').offsetTop-90,behavior:'smooth'})});
render();
