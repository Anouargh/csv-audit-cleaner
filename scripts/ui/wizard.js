"use strict";
// Keep source labels in this local editor. Only an explicit save exports them.
const wizard = (() => {
  const categories = {
    orders: {delivered:"Delivered", refused:"Refused", cancelled:"Cancelled", pending:"Pending"},
    lines: {posted:"Posted movement"}, payouts: {paid:"Executed payment"},
    kind: {collection:"Gross collection", eligible_fee:"Eligible fee", courier_paid_refund:"Courier-paid refund"}
  };
  const fields = {
    orders:["order_id","status","amount","currency","period"],
    lines:["event_id","batch_id","order_id","period","status","currency"],
    payouts:["payout_id","batch_id","period","status","amount","currency"]
  };
  const names = {order_id:"Order ID", event_id:"Event ID", batch_id:"Batch ID", payout_id:"Payment ID",
    status:"Status", amount:"Amount", currency:"Currency", period:"Month", kind:"Movement type",
    collection:"Gross collection", eligible_fee:"Eligible fee", courier_paid_refund:"Courier-paid refund"};
  const roles = Object.keys(fields);
  let editors = {};
  function choice(parent,title,options,id) {
    const label=add(parent,"label",title);
    const select=add(label,"select");
    select.id=id;
    select.add(new Option("Choose…",""));
    for (const [value,text] of options) select.add(new Option(text,value));
    return select;
  }
  function action(parent,text,fn) {
    const button=add(parent,"button",text);
    button.type="button";
    button.onclick=fn;
    return button;
  }
  function editor(role,panel,tab) {
    const controls=add(panel,"div",undefined,"choices");
    const options={
      encoding:{"utf-8-sig":"UTF-8 / BOM",cp1252:"Windows-1252",cp1256:"Windows-1256"},
      delimiter:{",":"Comma",";":"Semicolon","\t":"Tab"},
      decimal:{".":"Dot",",":"Comma"},grouping:{none:"None",".":"Dot",",":"Comma"}
    };
    if (role==="lines") options.layout={long:"One row per movement",wide:"One row per shipment"};
    const settings={};
    for (const [key,opts] of Object.entries(options)) {
      settings[key]=choice(controls,key[0].toUpperCase()+key.slice(1),Object.entries(opts),role+"-"+key);
    }
    action(panel,"Read column names",()=>load(false));
    const columns=add(panel,"div"), values=add(panel,"div");
    const info=add(panel,"p");
    info.setAttribute("role","status");
    let generation=0, headers=[], assignments=[], mappings=null;
    function invalidate(all) {
      generation++;
      resetDeclarations();
      mappings=null;
      tab.classList.remove("done");
      values.replaceChildren();
      info.textContent="";
      if (all) {
        columns.replaceChildren();
        assignments=[];
        headers=[];
      }
    }
    controls.onchange=()=>invalidate(true);
    columns.onchange=()=>invalidate(false);
    function spec() {
      const result={};
      for (const [key,control] of Object.entries(settings)) {
        if (!control.value) throw Error("Choose each file convention and layout.");
        if (key!=="layout" || control.value==="wide") result[key]=control.value;
      }
      if (result.decimal===result.grouping) throw Error("Choose different decimal and grouping separators.");
      return result;
    }
    function required() {
      if (role!=="lines") return fields[role];
      return fields.lines.concat(settings.layout.value==="wide"?Object.keys(categories.kind):["kind","amount"]);
    }
    function selection() {
      const result={...spec(),columns:{},ignore:[]};
      assignments.forEach((control,i)=>{
        const key=control.value;
        if (!key) throw Error("Assign or explicitly ignore each source column.");
        if (key==="ignore") result.ignore.push(headers[i]);
        else {
          if (Object.hasOwn(result.columns,key)) throw Error("Assign each required field only once.");
          result.columns[key]=headers[i];
        }
      });
      const missing=required().filter(k=>!Object.hasOwn(result.columns,k));
      if (missing.length) throw Error("Still needed: "+missing.map(k=>names[k]).join(", "));
      return result;
    }
    async function load(meanings) {
      invalidate(!meanings);
      const request=generation;
      try {
        const file=$(role).files[0];
        if (!file || !/\.(csv|tsv)$/i.test(file.name)) throw Error("Select the matching CSV or TSV file first.");
        const {encoding,delimiter}=spec();
        const data={encoding,delimiter};
        if (meanings) {
          const selected=selection();
          data.categories={status:headers.indexOf(selected.columns.status)};
          if (selected.columns.kind) data.categories.kind=headers.indexOf(selected.columns.kind);
        }
        Object.assign(data,await attachment(file));
        if (generation!==request || !panel.isConnected) return;
        const response=await post("/inspect",data);
        if (generation!==request || !panel.isConnected) return;
        if (!meanings) {
          headers=response.headers;
          add(columns,"h3","Assign each column");
          const grid=add(columns,"div",undefined,"choices");
          const opts=required().map(k=>[k,names[k]]);
          opts.push(["ignore","Ignore · unrelated"]);
          assignments=headers.map((h,i)=>choice(grid,h,opts,role+"-field-"+i));
          add(columns,"p","Only ignore unrelated columns. The next step displays distinct labels from your selected status and movement columns.");
          action(columns,"Read selected labels",()=>load(true));
          assignments[0].focus();
        } else {
          mappings={};
          add(values,"h3","Confirm label meanings");
          const grid=add(values,"div",undefined,"choices");
          for (const [key,list] of Object.entries(response.values)) {
            const opts=Object.entries(categories[key==="kind"?"kind":role]);
            mappings[key]=list.map((v,i)=>[v,choice(grid,names[key]+" · "+v,opts,role+"-"+key+"-"+i)]);
          }
          values.onchange=()=>{
            resetDeclarations();
            const done=Object.values(mappings).flat().every(([,el])=>el.value);
            tab.classList.toggle("done",done);
            info.textContent=done?"Mapped. Check the other files and confirm your declarations.":"";
          };
          grid.querySelector("select").focus();
        }
      } catch(e) {
        if (generation===request) info.textContent=e.message;
      }
    }
    return {
      reset:()=>invalidate(true),
      build:()=>{
        const result=selection();
        if (!mappings) throw Error("Read the selected labels.");
        for (const [key,pairs] of Object.entries(mappings)) {
          if (pairs.some(([,el])=>!el.value)) throw Error("Choose a meaning for every label.");
          result[key]=Object.fromEntries(pairs.map(([label,el])=>[label,el.value]));
        }
        return result;
      }
    };
  }
  function init(active) {
    const root=$("wizard");
    root.replaceChildren();
    root.hidden=!active;
    editors={};
    if (!active) return;
    add(root,"h2","Map your exports");
    add(root,"p","Select each file’s format. Headers and chosen labels appear only in this editor.");
    const nav=add(root,"div",undefined,"steps");
    function show(role) {
      for (const el of nav.children) el.setAttribute("aria-pressed",String(el.dataset.role===role));
      for (const panel of root.querySelectorAll("section")) panel.hidden=panel.dataset.role!==role;
    }
    roles.forEach((role,i)=>{
      const tab=action(nav,(i+1)+" · "+["Orders","Detail","Payouts"][i],()=>show(role));
      tab.dataset.role=role;
      const panel=add(root,"section");
      panel.dataset.role=role;
      editors[role]=editor(role,panel,tab);
    });
    show("orders");
  }
  function build() {
    const config={};
    for (const role of roles) {
      try { config[role]=editors[role].build(); }
      catch(e) { throw Error(labels[role]+": "+e.message); }
    }
    const file=new File([JSON.stringify(config,null,2)],"net-mapping.json");
    if (file.size>65536) throw Error("Mapping exceeds 64 KiB.");
    return file;
  }
  function offerSave(root) {
    const file=build();
    add(root,"p","Optional private mapping file includes source headers and status labels. Reuse in Net · custom CSV with mapping JSON.");
    action(root,"Save private mapping JSON",()=>{
      const link=document.createElement("a");
      link.href=URL.createObjectURL(file);
      urls.push(link.href);
      link.download=file.name;
      link.click();
    });
  }
  return {init,build,offerSave,reset:role=>editors[role].reset()};
})();
