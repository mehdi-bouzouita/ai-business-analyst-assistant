// Pure export transformations. No network, storage or execution of draft text.
const val = v => v === null || v === undefined ? 'Not confirmed' : Array.isArray(v) ? v.join('; ') : String(v);
export function csvCell(value) {
  let text = val(value);
  // Protect spreadsheet consumers from formula injection, including leading whitespace/control characters.
  if (/^[\s\u0000-\u001f]*[=+@-]/u.test(text) || /^[\t\r\n]/u.test(text)) text = "'" + text;
  return '"' + text.replaceAll('"','""') + '"';
}
const csv = rows => '\uFEFF' + rows.map(r=>r.map(csvCell).join(',')).join('\r\n') + '\r\n';
export function requirementsCsv(data) {
  const a=data.analysis;
  return csv([['ID','Type','Description','Priority','Priority rationale','Linked IDs','Evidence origin','Source quote','Evidence rationale'],
    ...a.business_requirements.map(x=>[x.id,'business',x.description,x.priority,x.priority_rationale,x.objective_ids,x.evidence.origin,x.evidence.source_quote,x.evidence.rationale]),
    ...a.system_requirements.map(x=>[x.id,x.category,x.description,x.priority,x.priority_rationale,x.business_requirement_ids,x.evidence.origin,x.evidence.source_quote,x.evidence.rationale])]);
}
export function backlogCsv(data) {
  const a=data.analysis;
  return csv([['ID','Stakeholder ID','Stakeholder role','Want','Benefit','Requirement IDs','Acceptance criteria'],...a.user_stories.map(x=>[x.id,x.stakeholder_id,a.stakeholders.find(s=>s.id===x.stakeholder_id)?.role,x.want,x.benefit,x.requirement_ids,x.acceptance_criteria.join('\n')])]);
}
export function exportEnvelope(data,origin) {
  // The complete original context is deliberately included; warn users before export.
  return {...data,export_metadata:{format_version:'1.0',origin,review_required:true}};
}
export function reportSections(data,origin) {
  const a=data.analysis,q=data.quality_report;
  const fields=(obj,keys)=>keys.map(([label,key])=>[label,val(obj[key])]);
  const evidence=x=>fields(x.evidence,[['Origin','origin'],['Source quotation','source_quote'],['Rationale','rationale']]);
  const item=(title,fields)=>({title,fields});
  const section=(title,items)=>({title,items});
  const texts=(title,values)=>section(title,values.map((x,i)=>item(String(i+1),[['Detail',x]])));
  return [section('Executive summary',[item('Draft status',[['Source',origin],['Human review','Required — not approved'],['Executive summary',a.executive_summary],['Problem statement',a.problem_statement]])]),
    texts('In scope',a.in_scope),texts('Out of scope',a.out_of_scope),
    section('Business objectives',a.objectives.map(x=>item(x.id,[['Description',x.description],...evidence(x)]))),
    section('Stakeholders',a.stakeholders.map(x=>item(`${x.id} · ${x.role}`,[['Needs',val(x.needs)],...evidence(x)]))),
    section('Business requirements',a.business_requirements.map(x=>item(x.id,[...fields(x,[['Description','description'],['Priority','priority'],['Priority rationale','priority_rationale'],['Objectives','objective_ids']]),...evidence(x)]))),
    section('System requirements',a.system_requirements.map(x=>item(x.id,[...fields(x,[['Type','category'],['Description','description'],['Priority','priority'],['Priority rationale','priority_rationale'],['Business requirements','business_requirement_ids']]),...evidence(x)]))),
    section('User stories',a.user_stories.map(x=>item(x.id,[...fields(x,[['Stakeholder','stakeholder_id'],['Want','want'],['Benefit','benefit'],['Requirements','requirement_ids']]),...x.acceptance_criteria.map((c,i)=>[`Acceptance criterion ${i+1}`,c])]))),
    section('Risks',a.risks.map(x=>item(x.id,fields(x,[['Description','description'],['Impact','impact'],['Likelihood','likelihood'],['Mitigation','mitigation']])))),
    section('Constraints',a.constraints.map((x,i)=>item(String(i+1),[['Description',x.description],...evidence(x)]))),texts('Assumptions',a.assumptions),
    section('Open questions',a.open_questions.map((x,i)=>item(String(i+1),fields(x,[['Question','question'],['Rationale','rationale']])))),
    section('KPIs',a.kpis.map(x=>item(`${x.id} · ${x.name}`,fields(x,[['Formula','formula'],['Unit','unit'],['Data source','data_source'],['Frequency','frequency'],['Baseline','baseline'],['Proposed target','proposed_target'],['Objectives','objective_ids']])))),
    section('Automation opportunities',a.automation_opportunities.map(x=>item(x.id,fields(x,[['Description','description'],['Trigger','trigger'],['Action','proposed_action'],['Integration','integration'],['Benefit','expected_benefit'],['Complexity','complexity'],['Human oversight','human_oversight'],['Requirements','requirement_ids']])))),
    section('Quality report',[item('Deterministic checks',[['Rules version',q.rules_version],['Status',q.status],['Errors',q.summary.errors],['Warnings',q.summary.warnings],['Limitation','Checks do not certify semantic correctness or stakeholder approval.'],...Object.entries(q.metrics).map(([k,v])=>[k.replaceAll('_',' '),typeof v==='object'?JSON.stringify(v):v])]),...q.issues.map(x=>item(`${x.severity} · ${x.code}`,fields(x,[['Path','path'],['Finding','message']])))]),
    section('Traceability',q.traceability.map(x=>item(x.system_requirement_id,fields(x,[['Category','category'],['Priority','priority'],['Business requirements','business_requirement_ids'],['Objectives','objective_ids'],['User stories','user_story_ids'],['Story-level criteria count','acceptance_criteria_count'],['KPIs','kpi_ids']])))),
    section('Original business context',[item('Input',[['Context',data.business_context??'Not supplied']])])];
}
// Escape raw markup and Markdown punctuation in untrusted strings, flatten newlines to avoid block injection.
const md = x => val(x).replace(/\s+/gu,' ').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replace(/[\\`*_{}\[\]()#!|~]/g,'\\$&');
export function markdownReport(data,origin) {
  const lines=[`# ${md(data.analysis.title)}`,'','> Draft for stakeholder review. Not approved.',''];
  for(const s of reportSections(data,origin)){lines.push(`## ${s.title}`,'');if(!s.items.length)lines.push('No items supplied.','');for(const i of s.items){lines.push(`### ${md(i.title)}`,'');for(const [k,v] of i.fields)lines.push(`- **${md(k)}:** ${md(v)}`);lines.push('');}}
  return lines.join('\n');
}
export function fileStem(title){return String(title).toLowerCase().replace(/[^a-z0-9]+/g,'-').replace(/^-+|-+$/g,'').slice(0,80)||'analystai-analysis';}
