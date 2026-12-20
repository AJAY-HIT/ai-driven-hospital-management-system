const $ = id => document.getElementById(id);
const form = $('booking'), fields = form.elements;
let slots, version = 0;
function notify(text, error=false) {
  $('message').className = error ? 'error' : '';
  $('message').textContent = text;
}
async function api(url, options) {
  const r = await fetch('/api/' + url, options);
  const data = await r.json();
  if (!r.ok) throw Error(typeof data.detail === 'string' ? data.detail : 'Check the date and slot.');
  return data;
}
async function refresh() {
  const v = ++version;
  const day = fields.day.value;
  if (!day) return;
  const data = await api('schedule?' + new URLSearchParams({day,team:fields.team.value}));
  if (v !== version) return;
  const {visits, forecast, mae} = data;
  const free = slots.filter(s=>!visits.some(item=>item.slot===s));
  fields.slot.replaceChildren(...free.map(s=>new Option(s,s)));
  form.querySelector('button').disabled = !free.length;
  $('stats').innerHTML = [['Booked',visits.length],['Slots free',free.length],['Expected visits',forecast[0].visits],
    ['Utilization',Math.round(visits.length/slots.length*100)+'%']].map(([k,n])=>'<article><small>'+k+'</small><b>'+n+'</b></article>').join('');
  $('bars').innerHTML = forecast.map(f=>{
    const label = new Date(f.day+'T12:00:00').toLocaleDateString('en-GB',{weekday:'short',day:'numeric',month:'short'});
    return '<div><span>'+label+'</span><i style="width:'+Math.min(100,f.visits/20*100)+'%"></i><b>'+f.visits+'</b></div>';
  }).join('');
  $('metric').textContent = 'Synthetic holdout error: '+mae+' visits per day (MAE). Forecasts are independent of current bookings.';
  $('visits').replaceChildren();
  $('empty').hidden = visits.length>0;
  for (const visit of visits) {
    const row = $('visits').insertRow();
    for (const key of ['slot','patient','team']) row.insertCell().textContent=visit[key];
    const button = document.createElement('button');
    button.textContent = 'Cancel';
    button.onclick = async () => {
      if (!confirm('Cancel the '+visit.slot+' booking for '+visit.patient+'?')) return;
      try { await api('visits/'+visit.id,{method:'DELETE'}); notify('Visit cancelled.'); await refresh(); }
      catch(e){ notify(e.message,true); }
    };
    row.insertCell().append(button);
  }
}
form.onsubmit = async event => {
  event.preventDefault();
  try {
    await api('visits',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(Object.fromEntries(new FormData(form)))});
    notify('Visit booked.');
    await refresh();
  } catch(e){ notify(e.message,true); }
};
async function boot() {
  const data = await api('options');
  slots=data.slots;
  fields.day.value=data.today;
  for (const k of ['team','patient']) fields[k].replaceChildren(...data[k+'s'].map(x=>new Option(x,x)));
  fields.day.onchange=fields.team.onchange=()=>{notify('');refresh().catch(e=>notify(e.message,true));};
  await refresh();
}
boot().catch(e=>notify(e.message,true));
