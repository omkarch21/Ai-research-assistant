import {useState} from 'react';
import test from './testResults.json';
import rows from './resultsData.json';
import './researchResults.css';

const names=['Full context · raw text','Hybrid · top 4','Efficient · top 12','Quality · full context'];
const measures=[
 ['Evidence F1','official_evidence_f1_pct'],['Evidence precision','evidence_token_precision_pct','%'],
 ['Evidence recall','evidence_token_recall_pct','%'],['Answer token F1','answer_token_f1_pct'],
 ['Paragraph precision','paragraph_precision_pct','%'],['Paragraph recall','paragraph_recall_pct','%'],
 ['Question hit rate','question_hit_rate_pct','%'],['Full evidence coverage','full_evidence_coverage_pct','%'],
 ['Mean reciprocal rank','selected_mrr'],['Valid responses','valid_response_count','/107'],
 ['Invalid JSON','invalid_json_rate_pct','%'],['Mean paragraphs selected','mean_selected_paragraphs'],
 ['Mean input tokens','mean_input_tokens'],['Mean output tokens','mean_output_tokens'],
 ['Total tokens','total_api_tokens'],['Mean request time','mean_request_wall_ms',' s'],
 ['Median request time','median_request_wall_ms',' s'],['95th percentile','p95_request_wall_ms',' s']
];
const fmt=(v,k,u='')=>(u===' s'?(v/1000).toFixed(2):k==='selected_mrr'?v.toFixed(4):Number.isInteger(v)?v.toLocaleString('en-US'):v.toFixed(2))+u;
function download(rows,file){
 const keys=Object.keys(rows[0]);
 const blob=new Blob([[keys.join(','),...rows.map(r=>keys.map(k=>r[k]).join(','))].join('\n')],{type:'text/csv'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=file;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
function Bars({items,max=100}){
 return items.map(([name,v,kind='local'])=><div className="rr-bar" key={name}><span>{name}</span><div><i className={kind} style={{width:(100*v/max)+'%'}}/></div><strong>{v>1000?v.toLocaleString("en-US"):v.toFixed(2)}</strong></div>);
}
function Explain(){
 const [ids,set]=useState([1]);
 const paras=['Training used CIFAR images','Model achieved 95 percent accuracy','Training lasted ten epochs'];
 const total=ids.reduce((s,i)=>s+paras[i].split(' ').length,0), hits=ids.includes(1)?5:0;
 return <section><h2>How paragraph selection affects Evidence F1</h2>
 <p>Illustrative example only. Which paragraph supports the reported accuracy? Select or remove evidence to see the score change.</p>
 {paras.map((p,i)=><label key={p}><input type="checkbox" checked={ids.includes(i)} onChange={()=>set(ids.includes(i)?ids.filter(j=>j!==i):[...ids,i])}/> P{i+1} · {p}{i===1?' (reference)':''}</label>)}
 <div className="rr-grid">{[['Precision',hits/(total||1)],['Recall',hits/5],['Evidence F1',2*hits/(total+5)]].map(([k,v])=><div key={k}>{k}<b>{(v*100).toFixed(2)}</b></div>)}</div>
 <p>{hits} matching tokens · {total} selected tokens · 5 reference tokens. F1 = 2 × matches / (selected + reference). The benchmark normalizes the evidence text and averages F1 across questions. Overlap alone cannot establish that an answer is true.</p></section>
}
export default function ResearchResults(){
 const [view,set]=useState(3),[metric,choose]=useState(0);
 const [,key,unit]=measures[metric];
 return <div className="rr">
 <header><div><small>AI RESEARCH ASSISTANT &nbsp; / &nbsp; SCIRIFF–QASPER</small>
 <h1>Research results</h1><p>{view===3?'Independent test · 213 questions across 159 papers':view===2?'Evidence scoring guide':'Validation · 107 questions across 89 papers'} · Gemini 3.5 Flash Lite</p></div><button onClick={()=>view===3?download(test,"SciRIFF_test_213.csv"):download(rows,"SciRIFF_validation_107.csv")}>↓ &nbsp; {view===3?"Test":"Validation"} CSV</button></header>
 <nav aria-label="Research results views">{[[3,'Independent test'],[0,'Validation comparison'],[1,'Validation metrics'],[2,'How it works']].map(([i,v])=><button key={v} aria-pressed={view===i} onClick={()=>set(i)}>{v}</button>)}</nav>
 {view===0&&<>
 <div className="rr-grid">
 <div>Quality mode · C3<b>60.39</b>Evidence F1 out of 100</div>
 <div>Published comparison<b>+5.29</b>F1 points vs SciLitLLM-14B</div>
 <div>Efficient mode · C2<b>58.48%</b>fewer total tokens than C3</div>
 </div>
 <section><h2>Evidence F1 on the validation benchmark</h2>
 <p>Higher scores indicate greater overlap with reference evidence.</p>
 <Bars items={[[names[3]+' (C3)',60.3879,'quality'],[names[2]+' (C2)',56.3042,'efficient'],['SciLitLLM-14B',55.1,'published'],['SciLitLLM-7B',54.1,'published'],['Hybrid top 4 (C1)',53.2431],['Raw full context (C0)',50.7734],['GPT-4o',50.5,'published'],['GPT-3.5',39.8,'published']]}/>
 <p><em>Blue bars</em> show our Gemini experiments. Gray bars show results reported in <a href="https://arxiv.org/abs/2408.15545" target="_blank" rel="noreferrer">SciLitLLM, Table 3</a>. The 5.29-point difference is descriptive. We had no paired SciLitLLM predictions.</p></section>
 <section><h2>What changed with the same Gemini model?</h2>
 <p>C3 selects paragraph IDs while C0 writes evidence as text. Evidence recall rose from <strong>54.73% to 72.89%</strong>. Valid responses increased from 98 to 107.</p>
 <p>Evidence F1 rose by <strong>9.61 points</strong> (95% paper-clustered interval +3.68 to +15.72, Holm-adjusted p = 0.0024). On the 98 commonly valid responses, the gap narrowed to 4.80 points and answer F1 fell from 36.94 to 34.10.</p>
 <p>The primary validation comparison, C2 vs C1, gained 3.06 points (95% interval −1.36 to +7.55). That difference remains uncertain.</p></section></>}
 {view===1&&<>
 <section><h2>Compare the four configurations</h2>
 <select aria-label="Chart metric" value={metric} onChange={e=>choose(Number(e.target.value))}>{[0,1,2,3,14,15].map(i=><option key={i} value={i}>{measures[i][0]}{i===15?' (seconds)':''}</option>)}</select>
 <Bars max={metric===14?400000:metric===15?10:100} items={rows.map((r,i)=>[r.arm+' · '+names[i],r[key]/(unit===' s'?1000:1),['local','local','efficient','quality'][i]])}/>
 <p>Higher F1 is better. Lower token counts and request times are better. C0 and C1 ran earlier than C2 and C3, so timing differences are observational.</p></section>
 <section><h2>Validation measurements</h2><div className="rr-over"><table><thead><tr><th>Metric</th>{rows.map(r=><th key={r.arm}>{r.arm}</th>)}</tr></thead><tbody>{measures.map(([n,k,u])=><tr key={k}><td>{n}</td>{rows.map(r=><td key={r.arm}>{fmt(r[k],k,u)}</td>)}</tr>)}</tbody></table></div>
 <p>Phase 28A.12 · All 107 questions. Tokens include prompts and outputs. Answer token F1 and Evidence F1 measure different text. Neither is classification accuracy.</p></section></>}
 {view===2&&<>
 <section><h2>How the assistant cites a passage</h2>
 <p><strong>1. Number the paragraphs.</strong> C3 supplies all paragraphs in the benchmark input. C2 retrieves up to 12 using TF-IDF and BM25 with a minimum score of 0.08.</p>
 <p><strong>2. Ask Gemini for an answer and paragraph IDs.</strong> A response can cite P2 without retyping the evidence.</p>
 <p><strong>3. Validate the IDs.</strong> The application maps valid selections back to the original paragraph text. A valid pointer establishes where the passage came from. A reader still needs to check its meaning.</p></section>
 <Explain/>
 <section><h2>Why we kept the answer separate from filtering</h2><p>In a separate validation experiment, strict claim filtering and recovery reduced Evidence F1 from 53.24 to 36.68. The pipeline abstained on 32 answerable questions. C2 and C3 omit this filter. The benchmark starts from supplied paper text and does not evaluate PDF extraction.</p></section></>}
 {view===3&&<TestReport/>}
 <footer>Saved experimental results &nbsp;·&nbsp; SciRIFF 4096 &nbsp;·&nbsp; qasper_abstractive_qa &nbsp;·&nbsp; No live model requests</footer>
 </div>
}

const fields=[
 ...measures.slice(0,9),['Valid responses','valid_response_count','/213'],
 ['Source provenance','source_provenance_pct','%'],['Invalid paragraph IDs','invalid_paragraph_id_rate_pct','%'],
 ['Mean selected paragraphs','mean_selected_paragraphs'],
 ['Input tokens','total_input_tokens'],['Output tokens','total_output_tokens'],
 ['Total tokens','total_token_consumption'],['End-to-end mean','end_to_end_latency_mean_ms',' s'],
 ...measures.slice(15)
];
function TestReport(){
 const [index,pick]=useState(0);
 const [base,efficient,quality]=test;
 const [,key,unit]=fields[index];
 const vs=test.map(r=>r[key]/(unit===' s'?1000:1));
 const delta=(k)=> (quality[k]-base[k]).toFixed(2);
 return <>
 <div className="rr-grid">
 <div>C3 · Structured full context<b>{quality.official_evidence_f1_pct.toFixed(2)}</b>Evidence F1 out of 100</div>
 <div>Gain over raw Gemini (C0)<b>+{delta('official_evidence_f1_pct')}</b>F1 points · 95% CI +3.82 to +11.92</div>
 <div>C2 · Hybrid retrieval<b>{((1-efficient.total_token_consumption/quality.total_token_consumption)*100).toFixed(2)}%</b>fewer total tokens than C3</div>
 </div>
 <section><small>PHASE 28B · SCORED · 639 / 639 RESPONSES</small>
 <h2>What changed with paragraph IDs?</h2>
 <p>Both C0 and C3 received the same full benchmark context. C0 generated evidence text. C3 selected paragraph IDs, which the assistant mapped back to the source text.</p>
 <select aria-label="Test chart metric" value={index} onChange={e=>pick(Number(e.target.value))}>
 {[0,1,2,3,4,5,6,7,15,16].map(i=><option key={i} value={i}>{fields[i][0]}{i===16?' (seconds)':''}</option>)}
 </select>
 <Bars max={unit===' s'||index===15?Math.max(...vs)*1.1:100} items={test.map((r,i)=>[r.arm+' · '+['Raw full context','Hybrid top 12','Paragraph IDs'][i],vs[i],['local','efficient','quality'][i]])}/>
 <p>{index>=15?'Lower values are better. Times include variation in service and retry delays.':'Higher scores are better. F1 measures normalized token overlap.'} All three configurations used the same 213 questions.</p></section>
 <section><h2>Where the gain came from</h2>
 <p>Evidence recall rose from <strong>60.70% to 75.57%</strong> while precision changed by only +0.40 points. C3 improved Evidence F1 on 111 questions, tied on 49 and scored lower on 53.</p>
 <p>The paired comparison resampled 159 papers 10,000 times (bootstrap p = 0.0002). On the 206 questions with valid responses from every configuration, C3 still led C0 by <strong>5.70 points</strong>.</p>
 <p>Answer token F1 rose by 1.44 points (95% CI −1.47 to +4.39). The evidence gain does not establish an improvement in answer accuracy.</p></section>
 <section><h2>What the smaller prompt saved</h2>
 <p>C2 used 454,126 fewer tokens than C3 and scored 8.68 Evidence F1 points lower. Its retrieval threshold left 9 questions without candidate paragraphs. C3 used 35,224 more tokens than C0.</p></section>
 <section><h2>Independent test measurements</h2>
 <div className="rr-over"><table><thead><tr><th>Metric</th>{test.map(r=><th key={r.arm}>{r.arm}</th>)}</tr></thead>
 <tbody>{fields.map(([label,k,u])=><tr key={k}><td>{label}</td>{test.map(r=><td key={r.arm}>{r[k]===''?'N/A':fmt(r[k],k,u)}</td>)}</tr>)}</tbody></table></div>
 <p>SciRIFF 4096/test uses bounded paper excerpts and provides an answer-length hint. Full context here means all supplied paragraphs. These scores do not assess PDF extraction or unrestricted full papers. Published SciLitLLM scores appear separately under validation.</p></section>
 </>
}
