import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {csvCell,requirementsCsv,backlogCsv,exportEnvelope,reportSections,markdownReport,fileStem} from '../frontend/js/exports.js';
const load = id => JSON.parse(readFileSync(new URL(`../frontend/demo/${id}.json`,import.meta.url),'utf8'));
const erp=load('erp');
test('CSV neutralizes formulas, controls and quotes',()=>{
  for(const x of ['=1+2',' +SUM(A1)','\t@foo','-1','\rvalue'])assert.ok(csvCell(x).startsWith('"\''));
  assert.equal(csvCell('He said "hello"'),'"He said ""hello"""');
});
test('requirements and backlog cover all records',()=>{
  for(const id of ['erp','crm','operations']){const d=load(id);const req=requirementsCsv(d),backlog=backlogCsv(d);for(const r of [...d.analysis.business_requirements,...d.analysis.system_requirements])assert.ok(req.includes(`"${r.id}"`));for(const s of d.analysis.user_stories)assert.ok(backlog.includes(`"${s.id}"`));assert.ok(req.startsWith('\uFEFF'));}
});
test('complete JSON retains context and mandatory review',()=>{const exported=exportEnvelope(erp,'Recorded AI generation');assert.deepEqual(exported.analysis,erp.analysis);assert.equal(exported.business_context,erp.business_context);assert.equal(exported.review_required,true);assert.equal(exported.export_metadata.review_required,true);assert.equal(erp.export_metadata,undefined);});
test('Markdown contains all report sections and escapes raw HTML',()=>{const d=structuredClone(erp);d.analysis.title='<script>alert(1)</script>';const md=markdownReport(d,'Recorded AI');assert.ok(!md.includes('<script>'));for(const s of reportSections(d,'Recorded AI'))assert.ok(md.includes(`## ${s.title}`));assert.ok(md.includes('Draft for stakeholder review'));});
test('filename is bounded and filesystem safe',()=>{assert.equal(fileStem('///'),'analystai-analysis');assert.equal(fileStem('a'.repeat(200)).length,80);assert.equal(fileStem('Hello / World!'),'hello-world');});
