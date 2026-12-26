import fs from "node:fs/promises";
import {Workbook,SpreadsheetFile} from "@oai/artifact-tool";
const dir=process.argv[2]||process.cwd();const src=dir+'/workbook_tables';
for(const [key,file] of [['model','financial_model'],['validation','financial_validation'],['dictionary','data_dictionary']]){
 const data=JSON.parse(await fs.readFile(src+'/'+key+'.json','utf8'));const wb=Workbook.create({defaultFont:'Helvetica Neue'});
 for(const name of Object.keys(data))wb.worksheets.add(name);
 for(const [name,rows] of Object.entries(data)){
 const s=wb.worksheets.getItem(name),n=rows.length,w=rows[0].length;
 s.showGridLines=false;s.getRange('B2').values=[[name]];s.getRange('B3').values=[[name]];s.getRange('A:A').format.columnWidth=2.83203125;
 const title=s.getRangeByIndexes(1,1,1,w);title.format.font={name:'Helvetica Neue',size:14,bold:true,color:'#233B50'};title.format.borders={bottom:{style:'thin',color:'#336B87'}};
 const range=s.getRangeByIndexes(4,1,n,w);range.values=rows;range.format.font={name:'Helvetica Neue',size:10,color:'#233B50'};range.format.rowHeight=14;range.format.verticalAlignment='center';
 const head=s.getRangeByIndexes(4,1,1,w);head.format.fill='#233B50';head.format.font={name:'Helvetica Neue',size:10,bold:true,color:'#FFFFFF'};head.format.wrapText=true;head.format.rowHeight=30;head.format.horizontalAlignment='center';
 for(let i=0;i<w;i++){const ss=rows.slice(0,80).map(r=>String(r[i]??''));let wid=Math.max(13,Math.min(62,Math.max(...ss.map(x=>x.length))+2));const col=s.getRangeByIndexes(4,i+1,n,1);col.format.columnWidth=wid;
 if(rows.slice(1).some(r=>typeof r[i]==='number'))s.getRangeByIndexes(5,i+1,n-1,1).setNumberFormat('#,##0.000000;(#,##0.000000);0');}
 if(n>15)s.freezePanes.freezeRows(5);
 const form=(a,f)=>{s.getRange(a).formulas=[[f]];s.getRange(a).format.font.color='#141414';};
 const input=(a)=>{s.getRange(a).format.fill='#FFF0D8';s.getRange(a).format.font.color='#175CA8'};
 const repeat=(col,fn)=>{s.getRange(col+'6:'+col+(n+4)).formulas=Array.from({length:n-1},(_,i)=>[fn(i+6)]);};
 if(name==='Executive Summary'){form('C7',"=SUM('Corporate Currency Exposure'!L6:L149)");form('C8',"=SUM('Corporate Currency Exposure'!K6:K149)");form('C9',"='Portfolio VaR'!E6");form('C10',"='Portfolio VaR'!F6");}
 if(name==='Cross Exchange Rates'){repeat('E',r=>'=C'+r+'/D'+r);repeat('F',r=>'=1/E'+r);}
 if(name==='Interest Rate Differentials')repeat('F',r=>'=D'+r+'-E'+r);
 if(name==='Purchasing Power Parity'){input('B6:E6');input('G6:H6');form('F6','=B6*EXP((C6-D6)*E6)');form('I6','=G6/H6');}
 if(name==='Covered Interest Rate Parity'){repeat('G',r=>'=EXP(-E'+r+'*C'+r+')');repeat('H',r=>'=EXP(-F'+r+'*C'+r+')');repeat('I',r=>'=D'+r+'*H'+r+'/G'+r);}
 if(name==='Uncovered Interest Rate Parity')repeat('G',r=>'=D'+r+'*EXP((E'+r+'-F'+r+')*C'+r+')');
 if(name==='International Fisher Effect'){input('B6:C6');input('E6:F6');form('D6','=EXP(B6-C6)-1');form('G6','=EXP(E6-F6)-1');}
 if(name==='FX Forward Pricing'){repeat('G',r=>'=C'+r+'*EXP((E'+r+'-F'+r+')*D'+r+')');repeat('H',r=>'=G'+r+'-C'+r);}
 if(name==='Forward Contract Valuation')repeat('I',r=>'=H'+r+'*(C'+r+'*EXP(-G'+r+'*E'+r+')-D'+r+'*EXP(-F'+r+'*E'+r+'))');
 if(name==='Non-Deliverable Forwards')repeat('F',r=>'=C'+r+'*(E'+r+'-D'+r+')');
 if(name==='Garman-Kohlhagen Model'){
 input('C6:I6');form('J6','=IF(OR(C6<=0,D6<=0,E6<=0,H6<=0),0,(LN(C6/D6)+(F6-G6+H6^2/2)*E6)/(H6*SQRT(E6)))');form('K6','=J6-H6*SQRT(MAX(E6,0))');form('L6','=IF(OR(C6<=0,D6<=0,E6<0,H6<0),"INVALID",IF(OR(E6=0,H6=0),IF(I6="call",MAX(C6*EXP(-G6*E6)-D6*EXP(-F6*E6),0),MAX(D6*EXP(-F6*E6)-C6*EXP(-G6*E6),0)),IF(I6="call",C6*EXP(-G6*E6)*NORM.S.DIST(J6,TRUE)-D6*EXP(-F6*E6)*NORM.S.DIST(K6,TRUE),D6*EXP(-F6*E6)*NORM.S.DIST(-K6,TRUE)-C6*EXP(-G6*E6)*NORM.S.DIST(-J6,TRUE))))');
 }
 // Corporate fields: B id C currency D type E classification F years G amount H spot I date J flag K source L equivalent M gross N current.
 if(name==='Corporate Currency Exposure'){input('G6:H149');repeat('L',r=>'=G'+r+'*H'+r);repeat('M',r=>'=ABS(L'+r+')');repeat('N',r=>'=IF(J'+r+',0,L'+r+')');}
 if(['Forward Hedging','Option Hedging','Money Market Hedging','Currency Collar Strategies'].includes(name))repeat('J',r=>'=G'+r+'+H'+r+'-I'+r);
 if(name==='Hedging Effectiveness')repeat('G',r=>'=1-D'+r+'/F'+r);
 if(name==='Validation and Reconciliation'){form('D7',"=SUM('International Accounting'!D6:D15)-SUM('International Accounting'!E6:E15)");form('D8',"='Covered Interest Rate Parity'!I6-'Covered Interest Rate Parity'!D6*'Covered Interest Rate Parity'!H6/'Covered Interest Rate Parity'!G6");}
 if(name==='Executive Summary'){form('C7',"=SUM('Corporate Currency Exposure'!M6:M149)");form('C8',"=SUM('Corporate Currency Exposure'!L6:L149)");}
 if(name==='Reference Cases'){s.getRange('C6:C'+(n+4)).format.columnWidth=40;s.getRange('D6:D'+(n+4)).format.columnWidth=65;}
 }
 wb.recalculate();
 if(key==='model'){console.log('summary',JSON.stringify(wb.worksheets.getItem('Executive Summary').getRange('B6:C12').values));console.log('GK',JSON.stringify(wb.worksheets.getItem('Garman-Kohlhagen Model').getRange('J6:M6').values));}
 const out=await SpreadsheetFile.exportXlsx(wb);await out.save(dir+'/'+file+'.xlsx');console.log('saved '+file);
 if(key==='model'){for(const name of ['Executive Summary','Garman-Kohlhagen Model','Covered Interest Rate Parity']){try{const blob=await wb.render({sheetName:name,range:'B2:M10',scale:1,format:'png'});await fs.writeFile(src+'/'+name+'.png',new Uint8Array(await blob.arrayBuffer()))}catch(e){console.log('render',e.message)}}}
}
