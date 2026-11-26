'use strict';
const $ = id => document.getElementById(id);
const escapeHTML = value => String(value).replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const fmt = value => value == null ? '—' : Number(Number(value).toPrecision(10)).toString();
const math = latex => `<div class="formula">\\(${escapeHTML(latex)}\\)</div>`;
let result = null;
let selected = 0;
let busy = false;
const initialOverview = $('overview').innerHTML;
function typeset() { if (window.MathJax?.typesetPromise) window.MathJax.typesetPromise().catch(() => {}); }
function tab(name) {
  document.querySelectorAll('.pane').forEach(pane => pane.hidden = pane.id !== name);
  document.querySelectorAll('[data-tab]').forEach(button => {button.classList.toggle('active', button.dataset.tab === name);button.setAttribute('aria-pressed', String(button.dataset.tab === name));});
  if (name === 'graph' && result) drawGraph();
  if (name === 'calculus' && window.Plotly && $('integral-plot').data) Plotly.Plots.resize($('integral-plot'));
  typeset();
}
document.querySelectorAll('[data-tab]').forEach(button => button.addEventListener('click', () => tab(button.dataset.tab)));
const keys = ['sin','cos','tan','ln','log','⌫','7','8','9','(',')','^','4','5','6','×','÷','sqrt','1','2','3','+','−','exp','0','.','x','π','e','**'];
keys.forEach(key => {
  const button = document.createElement('button');
  button.type = 'button'; button.textContent = key;
  button.className = /[0-9.]/.test(key) ? '' : 'operator';
  if (key === '⌫') button.setAttribute('aria-label','ลบตัวอักษรก่อนเคอร์เซอร์');
  button.addEventListener('mousedown', event => event.preventDefault());
  button.addEventListener('click', () => {
    const input = $('function'); let start = input.selectionStart, end = input.selectionEnd;
    let insertion = ({'×':'*','÷':'/','−':'-','π':'pi'})[key] || key;
    if (['sin','cos','tan','ln','log','sqrt','exp'].includes(key)) insertion += '(';
    if (key === '⌫') {insertion = ''; if (start === end) start = Math.max(0,start-1);}
    input.setRangeText(insertion,start,end,'end'); input.focus();
  });
  $('keypad').append(button);
});
function methodChanged() {
  const newton = $('method').value === 'newton';
  $('newton-fields').hidden = !newton;
  $('interval-fields').hidden = newton && !$('optional-bracket').checked;
  $('check').hidden = $('interval-fields').hidden;
  $('method-help').textContent = ({bisection:'แบ่งช่วงคร่อมรากออกเป็นสองส่วนในแต่ละรอบ',false_position:'ใช้เส้น Secant ตัดแกน x · Classical Regula Falsi',newton:'ใช้เส้น Tangent และอนุพันธ์อัตโนมัติ · ไม่รับประกันการลู่เข้า'})[$('method').value];
  $('bracket-status').hidden = true;
}
$('method').addEventListener('change',methodChanged);
$('optional-bracket').addEventListener('change',methodChanged);
['function','xl','xr'].forEach(id => $(id).addEventListener('input', () => {$('bracket-status').hidden = true;}));
function example(expression) {
  $('bracket-status').hidden = true;
  $('function').value = expression;
  $('xl').value = expression.startsWith('cos') ? 0 : 1;
  $('xr').value = expression.startsWith('cos') ? 1 : 2;
  $('x0').value = expression.startsWith('cos') ? .5 : 1.5;
}
document.querySelectorAll('[data-example]').forEach(button => button.addEventListener('click', () => example(button.dataset.example)));
function bindExample() { $('try-example')?.addEventListener('click', () => {example('x^3-x-2');$('form').requestSubmit();}); }
bindExample();
function numeric(id) { if ($(id).value.trim() === '') throw Error(`กรุณากรอก ${id}`); const value = Number($(id).value); if (!Number.isFinite(value)) throw Error(`${id} ต้องเป็นจำนวนจริงจำกัด`); return value; }
function baseData() { if (!$('function').value.trim()) throw Error('กรุณากรอกฟังก์ชัน f(x)'); return {function:$('function').value.trim()}; }
function message(text, error = false) { $('message').hidden = !text; $('message').textContent = text; $('message').className = error ? 'error' : ''; }
async function api(action, data) {
  const response = await fetch(`/api/${action}`, {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
  const payload = await response.json(); if (!response.ok) throw Error(payload.error || 'ไม่สามารถคำนวณได้'); return payload;
}
async function task(work) {
  if (busy) return;
  busy = true; message('กำลังคำนวณ…'); $('result-badge').textContent = 'COMPUTING';
  document.querySelectorAll('form input, form select, form button, #run-calculus, #a, #b, #definite').forEach(el => el.disabled = true);
  try {await work();} catch(error) {message(error.message,true);$('result-badge').textContent = 'ERROR';}
  finally {busy = false; document.querySelectorAll('input,select,button').forEach(el => el.disabled = false); if ($('result-badge').textContent === 'COMPUTING') $('result-badge').textContent = 'READY';}
}
function showBracket(check) {
  const el = $('bracket-status'); el.hidden = false;
  el.className = 'notice ' + ({bracketed:'success',endpoint:'',uncertain:'warning',no_sign_change:'error'})[check.status];
  el.textContent = `${check.message} · f(xl) = ${fmt(check.f_xl)}, f(xr) = ${fmt(check.f_xr)}, ผลคูณ = ${fmt(check.product)}`;
}
$('check').addEventListener('click', () => task(async () => {const data = {...baseData(),xl:numeric('xl'),xr:numeric('xr')}; const payload = await api('check-bracketing',data); showBracket(payload.bracketing);message('ตรวจสอบช่วงเรียบร้อย');}));
$('form').addEventListener('submit', event => {event.preventDefault(); task(async () => {
  const data = {...baseData(),method:$('method').value,tolerance:numeric('tolerance'),max_iterations:numeric('max_iterations')};
  if (data.method === 'newton') data.x0 = numeric('x0'); else {data.xl=numeric('xl');data.xr=numeric('xr');}
  result = await api('calculate',data); selected = 0; renderResult();tab('overview');
});});
function renderResult() {
  const r = result;
  $('result-badge').textContent = r.convergence_status.toUpperCase();
  message(r.stopping_reason, !r.success);
  if (r.bracketing) showBracket(r.bracketing);
  else $('bracket-status').hidden = true;
  $('overview').innerHTML = `<div class="root-card"><p class="eyebrow">${r.success?'ROOT APPROXIMATION':'LATEST APPROXIMATION · ยังไม่ยืนยันราก'}</p><span class="root">${fmt(r.root)}</span><small>${escapeHTML(r.method)} · ${escapeHTML(r.convergence_status)}</small></div><div class="metrics"><div class="metric"><small>f(root) · Residual</small><strong>${fmt(r.f_at_root)}</strong></div><div class="metric"><small>Iterations</small><strong>${r.iterations}</strong></div><div class="metric"><small>Final error (%)</small><strong>${fmt(r.final_error)}</strong></div></div>${math('f(x)='+r.original_function)}${math("f'(x)="+r.derivative)}<div class="notice ${r.success?'success':'warning'}">${escapeHTML(r.stopping_reason)}</div><p class="hint">Tolerance ใช้ |f(x)| เท่านั้น · Error (%) = |(x ใหม่ − x เก่า) / x ใหม่| × 100; เมื่อ x ใหม่ = 0 ดู absolute step ในตารางแทน</p>${r.warnings.map(w=>`<div class="notice warning">${escapeHTML(w)}</div>`).join('')}`;
  const formulas = {bisection:'x_m=\\frac{x_l+x_r}{2}',false_position:'x_{est}=\\frac{x_l f(x_r)-x_r f(x_l)}{f(x_r)-f(x_l)}',newton:"x_{n+1}=x_n-\\frac{f(x_n)}{f'(x_n)}"};
  $('steps').innerHTML = `<h2>กำหนดโจทย์</h2>${math('f(x)='+r.original_function)}${math(formulas[r.method])}${r.bracketing?`<p class="hint">ช่วงเริ่มต้น [${fmt(r.bracketing.xl)}, ${fmt(r.bracketing.xr)}] · f(xl) = ${fmt(r.bracketing.f_xl)}, f(xr) = ${fmt(r.bracketing.f_xr)}, ผลคูณ = ${fmt(r.bracketing.product)}</p><div class="notice">${escapeHTML(r.bracketing.message)}</div>`:math("f'(x)="+r.derivative)}${r.steps.map(s=>`<article class="step"><h3>Iteration ${s.iteration}</h3>${math(s.formula)}<p>${escapeHTML(s.explanation)}</p><p>${escapeHTML(s.error)}</p></article>`).join('')}<article class="step"><h3>สรุปผล</h3><p>x = ${fmt(r.root)}, f(x) = ${fmt(r.f_at_root)}, ${r.iterations} รอบ, Error = ${fmt(r.final_error)}%</p><p>${escapeHTML(r.stopping_reason)}</p></article>`;
  const columns = r.method === 'newton' ? ['iteration','x_n','f_xn','derivative','x_next','f_est','error_percent','absolute_step'] : ['iteration','xl','xr','x_est','f_xl','f_xr','f_est','error_percent','absolute_step'];
  const labels = {iteration:'รอบ',x_n:'x_n',f_xn:'f(x_n)',derivative:"f′(x_n)",x_next:'x_(n+1)',xl:'xl',xr:'xr',x_est:r.method==='bisection'?'xm':'x_est',f_xl:'f(xl)',f_xr:'f(xr)',f_est:'f(estimate)',error_percent:'Error (%)',absolute_step:'Absolute step'};
  $('table').innerHTML = `<p class="hint">คลิกแถว หรือกด Enter เพื่อเปิดกราฟของรอบนั้น</p><div class="table-scroll"><table><thead><tr>${columns.map(c=>`<th scope="col">${labels[c]}</th>`).join('')}</tr></thead><tbody>${r.iteration_table.map((row,index)=>`<tr tabindex="0" data-row="${index}" aria-label="ดูกราฟรอบ ${row.iteration}">${columns.map(c=>`<td>${fmt(row[c])}</td>`).join('')}</tr>`).join('')}</tbody></table></div>`;
  document.querySelectorAll('[data-row]').forEach(row => {const pick=()=>{selected=Number(row.dataset.row);tab('graph');};row.addEventListener('click',pick);row.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();pick();}});});
  typeset();
}
const plotLayout = () => ({paper_bgcolor:'transparent',plot_bgcolor:'transparent',font:{color:'#b5c3da',family:'Segoe UI'},margin:{t:30,r:20,b:50,l:55},xaxis:{gridcolor:'#26334b',zerolinecolor:'#536682',title:{text:'x'}},yaxis:{gridcolor:'#26334b',zerolinecolor:'#536682',title:{text:'f(x)'}},legend:{orientation:'h',y:-.2},hovermode:'closest',autosize:true});
function drawGraph() {
  if (!window.Plotly) { $('plot').textContent = 'ไม่พบ Plotly: รัน python prepare_assets.py แล้วโหลดหน้าใหม่'; return; }
  const r=result, g=r.graph_data;
  if (!g || !g.x.length) {Plotly.purge($('plot'));$('plot').textContent=g?.warning||'ไม่มีข้อมูลกราฟ';return;}
  const traces=[{x:g.x,y:g.y,name:'f(x)',mode:'lines',line:{color:'#70d7e6',width:2},connectgaps:false}];
  const rows=r.iteration_table;
  traces.push({x:rows.map(row=>row.x_est??row.x_next),y:rows.map(row=>row.f_est),name:'Iteration points',mode:'markers',marker:{color:'#9687ff',size:6}});
  if (r.root!==null) traces.push({x:[r.root],y:[r.f_at_root],name:r.success?'Root':'Latest estimate',mode:'markers',marker:{color:r.success?'#7ce3b0':'#f0ce7a',size:11,symbol:'diamond'}});
  const layout=plotLayout();layout.shapes=[];
  function bounds(interval,color,dash) {if(!interval)return; interval.forEach(x=>layout.shapes.push({type:'line',x0:x,x1:x,y0:0,y1:1,yref:'paper',line:{color,dash,width:1}}));}
  bounds(r.initial_interval,'#7c89a8','dot');
  const row=rows[selected];
  if(row){const x=row.x_est??row.x_next;traces.push({x:[x],y:[row.f_est],mode:'markers',name:`รอบ ${row.iteration}`,marker:{color:'#f0ce7a',size:12,symbol:'circle-open'}});
    bounds(row.xl===undefined?null:[row.xl,row.xr],'#9687ff','dash');
    if(r.method==='false_position')traces.push({x:[row.xl,row.xr],y:[row.f_xl,row.f_xr],mode:'lines',name:'Secant',line:{color:'#f0ce7a',dash:'dash'}});
    if(r.method==='newton')traces.push({x:[row.x_n,row.x_next],y:[row.f_xn,0],mode:'lines+markers',name:'Tangent',line:{color:'#f0ce7a',dash:'dash'}});
    if(r.method==='bisection')bounds([x],'#f0ce7a','solid');
  }
  Plotly.react($('plot'),traces,layout,{responsive:true,displaylogo:false,scrollZoom:true});
}
$('run-calculus').addEventListener('click',()=>task(async()=>{
  const data=baseData();if($('definite').checked){data.a=numeric('a');data.b=numeric('b');}
  $('calculus-result').replaceChildren();if(window.Plotly)Plotly.purge($('integral-plot'));$('integral-plot').replaceChildren();
  const c=await api('calculus',data);
  $('calculus-result').innerHTML=math('f(x)='+c.function)+math("f'(x)="+c.derivative)+(c.antiderivative?math('\\int f(x)\\,dx='+c.antiderivative+'+C'):`<p>${escapeHTML(c.integral_message)}</p>`);
  if(c.definite){const d=c.definite;$('calculus-result').innerHTML+=math(`\\int_{${d.a}}^{${d.b}} f(x)\\,dx \\approx ${d.value}`)+`<p class="hint">Estimated numerical error: ${fmt(d.estimated_error)}${d.symbolic?' · ตรวจสอบตรงกับ symbolic result':''}</p>`+(d.symbolic?math('I='+d.symbolic):'');
    if(d.graph && window.Plotly){const g=d.graph;const sign=d.b>=d.a?1:-1;const traces=[{x:g.x,y:g.y,mode:'lines',name:'f(x)',line:{color:'#70d7e6'}},{x:g.x,y:g.y.map(y=>y===null?null:(y*sign>=0?y:0)),fill:'tozeroy',mode:'lines',name:'พื้นที่ให้ค่าบวก',line:{width:0},fillcolor:'#7ce3b044'},{x:g.x,y:g.y.map(y=>y===null?null:(y*sign<0?y:0)),fill:'tozeroy',mode:'lines',name:'พื้นที่ให้ค่าลบ',line:{width:0},fillcolor:'#ff9baf44'}];Plotly.react($('integral-plot'),traces,plotLayout(),{responsive:true,displaylogo:false});}
  }message('คำนวณ Calculus เรียบร้อย');typeset();
}));
$('form').addEventListener('reset',()=>{setTimeout(()=>{result=null;selected=0;$('overview').innerHTML=initialOverview;bindExample();$('steps').innerHTML='<p class="placeholder">คำนวณสมการเพื่อดูวิธีทำทีละขั้น</p>';$('table').replaceChildren();$('calculus-result').replaceChildren();if(window.Plotly){Plotly.purge($('plot'));Plotly.purge($('integral-plot'));}$('plot').replaceChildren();$('integral-plot').replaceChildren();$('a').value=0;$('b').value=1;$('definite').checked=true;$('result-badge').textContent='READY';message('');methodChanged();tab('overview');},0);});
window.addEventListener('load',()=>{if(!window.Plotly||!window.MathJax?.typesetPromise)message('ไลบรารีกราฟ/สมการยังไม่พร้อม กรุณารัน python prepare_assets.py',true);});
