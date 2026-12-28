"use strict";
const $ = id => document.getElementById(id);
const token = location.hash.slice(1);
history.replaceState(null, "", "/");
const roles = {gross:["orders","remittances"], mapped:["orders","remittances","config"],
               net:["orders","lines","payouts"]};
const labels = {orders:"Orders", remittances:"Gross remittances", config:"Mapping JSON",
                lines:"Collections and deductions", payouts:"Reported payouts"};
const urls = [];
let revision = 0;
let demoActive = false;
function add(parent, tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  parent.append(el);
  return el;
}
function clearResult() {
  revision++;
  urls.splice(0).forEach(url => URL.revokeObjectURL(url));
  $("result").replaceChildren();
}
function message(title, text, warn=false) {
  clearResult();
  add($("result"),"span",title,"badge"+(warn?" warn":""));
  add($("result"),"p",text);
  if (warn && innerWidth <= 850) $("result").scrollIntoView();
}
function reset() {
  message("Ready for files","Your balances, exceptions and downloads will appear here. Try the example to see a synthetic settlement.");
}
async function post(path, data) {
  const response = await fetch(path, {method:"POST", headers:{"Content-Type":"application/json",
    "X-Session":token}, body:JSON.stringify(data)});
  if (response.status === 403) throw Error("Reopen the full address printed in the terminal.");
  if (response.status === 413) throw Error("Request exceeds the local size limit.");
  const result = await response.json();
  if (!response.ok) throw Error(result.error);
  return result;
}
async function attachment(file) {
  if (!file || file.size > 2097152) throw Error("Select files up to 2 MiB each.");
  let type = file.name.split(".").pop().toLowerCase();
  if (type === "tsv") type = "csv";
  const bytes = new Uint8Array(await file.arrayBuffer());
  let str = "";
  for (let i=0; i<bytes.length; i+=8192) str += String.fromCharCode(...bytes.subarray(i,i+8192));
  return {type, data:btoa(str)};
}
function resetDeclarations() {
  $("confirmed").checked=$("deductions").checked=false;
  $("coverage").value="";
  reset();
}
function configure() {
  demoActive=false;
  $("currency").value="";
  $("period").value="";
  const mode = $("mode").value, net = mode === "net";
  $("files").replaceChildren();
  document.querySelectorAll(".net").forEach(el => {
    el.hidden = !net;
    el.querySelector("input,select").required = net;
  });
  $("confirmed").checked = $("deductions").checked = false;
  $("coverage").value = "";
  $("basis").textContent = net ? "Collections are gross COD and payouts are net for this month." :
    "Remittances are gross COD before fees, in the same currency and export window.";
  $("hint").textContent = mode === "mapped" ? "CSV or TSV + JSON. Review the preview before using the copies." :
    "Canonical CSV or plain XLSX · 2 MiB per file. Use text for IDs.";
  for (const role of roles[mode]) {
    const label = add($("files"),"label",labels[role]);
    const input = add(label,"input");
    input.type="file"; input.id=role; input.required=true;
    input.accept=role==="config"?".json":mode==="mapped"?".csv,.tsv":".csv,.xlsx";
    const holder = add($("files"),"div");
    input.onchange = async () => {
      if (demoActive) {
        for (const other of roles[mode]) if (other !== role) $(other).value="";
        $("currency").value=$("period").value="";
        demoActive=false;
      }
      resetDeclarations();
      holder.replaceChildren();
      const f = input.files[0];
      if (!f || !/\.xlsx$/i.test(f.name)) return;
      try {
        const result = await post("/sheets",await attachment(f));
        if (input.files[0] !== f || !input.isConnected) return;
        const select = add(add(holder,"label",labels[role]+" worksheet"),"select");
        select.onchange=resetDeclarations;
        select.id=role+"Sheet"; select.required=true;
        select.add(new Option("Choose sheet…",""));
        for (const name of result.sheets) select.add(new Option(name,name));
      } catch (e) {
        if (input.files[0] === f && input.isConnected) message("Fatal · cannot read workbook",e.message,true);
      }
    };
  }
  reset();
}
function details(label, data, open=false) {
  const el = add($("result"),"details");
  el.open=open;
  add(el,"summary",label);
  add(el,"pre",JSON.stringify(data,null,2));
}
function render({report, reports}, currency, example) {
  clearResult();
  const raw = JSON.parse(reports[report]);
  const r = raw.preview_audit || raw;
  const net = !!r.batches, totals = net ? r.compared_totals : r.totals;
  const root = $("result"), warn = r.status === "provisional";
  add(root,"span",warn?"Provisional · review exceptions":"Complete within contract","badge"+(warn?" warn":""));
  add(root,"h2",(example?"Synthetic example · ":"")+(net?"Settlement":raw.preview_audit?"Mapping preview":"Gross audit")+" · "+currency);
  if (warn) add(root,"p","Only eligible records are compared. Resolve exceptions before relying on balances.");
  if (net) add(root,"p",r.assumptions.period+" · "+r.assumptions.coverage+" ledger coverage");
  if (totals) {
    const cards = add(root,"div",undefined,"cards");
    const fields = net ? [["Expected net","expected_net"],["Reported paid","paid"],["Outstanding","outstanding"],
      ["Collected","collection"],["Eligible fees","eligible_fee"],["Courier refunds","courier_paid_refund"]] :
      [["Delivered","delivered"],["Remitted","remitted"],["Outstanding","outstanding"]];
    for (const [label,key] of fields) add(add(cards,"div",label,"card"),"strong",totals[key]);
    add(root,"p","Overpayment: "+totals.overpayment);
  } else add(root,"p","No comparable batches. Balances are unavailable.");
  const faces = net ? r.valid_order_faces : totals;
  add(root,"p","Delivered face: "+(net?faces.delivered_face:faces.delivered)+" · Refused face: "+faces.refused_face+" (not a loss)");
  if (net && totals) {
    const table = add(add(root,"div",undefined,"scroll"),"table");
    const head = add(table,"tr");
    for (const s of ["Batch","Expected","Paid","Outstanding","Overpaid"]) add(head,"th",s);
    for (const [id,b] of Object.entries(r.batches)) {
      const row = add(table,"tr");
      for (const v of [id,b.expected_net,b.paid,b.outstanding,b.overpayment]) add(row,"td",v);
    }
  }
  if (r.issues.length) details("Review items · "+r.issues.length+" (first 50)",r.issues.slice(0,50),warn);
  const pointers = {};
  for (const [key,meta] of Object.entries(r.inputs)) {
    const records = raw.sources?.[key]?.records || meta.accepted_sources || meta.valid_sources;
    pointers[key] = {input_rows:meta.input_rows, references:Object.entries(records).slice(0,20)};
  }
  details("Row references · first 20 per file",pointers);
  details("Source files & SHA-256",JSON.parse(reports["sources.json"]));
  add(root,"p","Download the full reports and source references.");
  for (const [name,body] of Object.entries(reports)) {
    const a = add(root,"a","↓ "+name);
    a.href = URL.createObjectURL(new Blob([body],{type:"application/octet-stream"}));
    urls.push(a.href);
    a.download=name;
  }
  if (innerWidth<=850) root.scrollIntoView();
}
async function submit(example) {
  message("Checking records","Reading files locally…");
  const current=revision;
  const mode=$("mode").value;
  const data={mode,currency:$("currency").value,period:$("period").value,coverage:$("coverage").value,
    confirmed:$("confirmed").checked,deductions:$("deductions").checked,files:{}};
  try {
    for (const role of roles[mode]) {
      data.files[role]=await attachment($(role).files[0]);
      data.files[role].sheet=$(role+"Sheet")?.value;
    }
    if (current !== revision) return;
    const result=await post("/run",data);
    if (current===revision) render(result,data.currency,example);
  } catch(e) {
    if (current===revision) message("Fatal · no report",e.message,true);
  }
}
$("mode").onchange=configure;
$("form").oninput=reset;
$("form").onsubmit=e=>{e.preventDefault();submit(demoActive);};
$("demo").onclick=()=>{
  $("mode").value="net"; configure();
  $("currency").value="MAD"; $("period").value="2026-01"; $("coverage").value="complete";
  $("confirmed").checked=$("deductions").checked=true;
  const demo = {
    orders:"order_id,status,amount,currency\n0001,delivered,300,MAD\n0002,refused,150,MAD",
    lines:"event_id,batch_id,order_id,period,kind,amount,currency\nL1,B01,0001,2026-01,collection,300,MAD\nL2,B01,0001,2026-01,eligible_fee,30,MAD\nL3,B01,0001,2026-01,courier_paid_refund,40,MAD",
    payouts:"payout_id,batch_id,period,amount,currency\nP1,B01,2026-01,200,MAD"
  };
  for (const [key,content] of Object.entries(demo)) {
    const dt=new DataTransfer();
    dt.items.add(new File([content],"example-"+key+".csv"));
    $(key).files=dt.files;
  }
  demoActive=true;
  submit(true);
};
configure();
if (!token) message("Session required","Open the full address printed in the terminal.",true);
