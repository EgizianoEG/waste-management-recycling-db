from pathlib import Path
import re,json,textwrap
SCRIPTS_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPTS_DIR.parent / 'data'
LATEX_DIR = SCRIPTS_DIR.parent / 'latex'
REPO_ROOT = SCRIPTS_DIR.parents[2]
def read(n):return json.loads((DATA_DIR / (n+'.json')).read_text(encoding='utf8'))
def esc(s):return re.sub(r'([_#%&{}$])',r'\\\1',s).replace('^',r'\textasciicircum{}').replace('~',r'\textasciitilde{}')
def start(n):return [r'\input{style}\renewcommand{\partnamex}{'+n+r'}\begin{document}']
def save(n):(LATEX_DIR / (n+'.tex')).write_text('\n'.join(out+[r'\end{document}']),encoding='utf8')
out=start('Appendix B / SQL and results')
sym=dict(zip('←→γτπσω⋈⟕∩∪−∧∨∈∉≥≤×·ρ',r'\leftarrow \to \gamma \tau \pi \sigma \omega \bowtie \mid\!\bowtie \cap \cup - \land \lor \in \notin \ge \le \times \cdot \rho'.split()))
alg=read('algebra1')|read('algebra2')
for num,r in sorted(alg.items()):
 sql=(REPO_ROOT / ('database/06_reports_dql/rpt_'+num+'.sql')).read_text(encoding='utf-8-sig')
 lines=[]
 sql=re.sub(r'--[^\n]*','',sql)
 sql=re.sub(r'\n +ON ', ' ON ',sql)
 sql=re.sub(r'\bSELECT\n +', 'SELECT ',sql)
 sql=re.sub(r'\n +(?=(?:rc|ct|cr|ua|z|tr|d|sr|il|ws)\.\w+[ ,])',' ',sql)
 sql=re.sub(r'CAST\(\n +','CAST(',sql)
 sql=re.sub(r'\n +AS DECIMAL',' AS DECIMAL',sql)
 sql=re.sub(r'\n +\) +AS ',') AS ',sql)
 if num=='02':
    r['purpose']='Group loads and outputs by batch before joining. IL means intake load. S, C and L represent sales, compost and landfill residue. Only assigned loads enter the batch totals.'
 for l in sql.splitlines():
    if l.strip():lines+=textwrap.wrap(' '*min(8,len(l)-len(l.lstrip()))+re.sub(' +',' ',l.strip()),102,subsequent_indent='      ',break_long_words=False,break_on_hyphens=False)
 out+=[r'\clearpage{\bfseries\color{sea}REPORT '+num+r'\quad / \quad SQL Server 2022\par}{\fontsize{18}{20}\selectfont\bfseries '+esc(r['title'])+r'\par}',esc(r['purpose']),r'\par{\color{sea}\bfseries SQL query}\par\vspace{-6pt}',r'{\fontsize{8.5}{9.95}\selectfont\begin{verbatim}',*lines,r'\end{verbatim}',r'}{\bfseries\color{sea}Extended relational algebra}\par',r'{\ttfamily\fontsize{8.9}{10.5}\selectfont\setlength{\parskip}{0pt}']
 for line in r['lines']:out.append(''.join('$'+sym[c]+'$' if c in sym else esc(c) for c in line)+r'\par')
 out += [r'}\medskip{\color{sea}\bfseries Query output}\par',r'\includegraphics[width=\linewidth,height=51mm,keepaspectratio]{screens/'+num+'.png}']
 print(num,len(lines))
out.append(r'\heading{REPORTS 03, 09 AND 10}{Query output continued}')
for num in ('03','09','10'):
    out.append(r'{\color{sea}\bfseries Report '+num+' / '+esc(alg[num]['title'])+r'}\par\includegraphics[width=\linewidth]{screens/'+num+r'-rest.png}\par')
save('queries')
cat=next((REPO_ROOT / 'docs/design').glob('12*.md')).read_text(encoding='utf8')
fields=read('fields')
out=start('Appendix A / Data dictionary')
order=re.findall(r'^#### \d+\. \x60(\w+)\x60',cat,re.M)
assert len(order)==28 and set(order)=={r[0] for r in fields}
notes={}
for t,chunk in zip(order,re.split(r'^#### \d+\. ',cat,flags=re.M)[1:]):
 for l in chunk.splitlines():
    if not l.startswith('| \x60'):continue
    parts=[x.strip().replace('\x60','').replace('**','') for x in l.strip('|').split('|')]
    if len(parts)>=5:notes[t,parts[0]]=' '.join(x for x in parts[4:] if x and not x.startswith(('pk_','fk_','uq_','DEFAULT')))
groups=[[1,2,3],[4,5],[6,7,8],[9,10,11],[12,13,14],[15,16,17],[18,19],[20,21,22],[23,24],[25,26,27],[28]]
for g,group in enumerate(groups):
 out.append(r'\heading{FIELD CATALOG\quad / \quad '+str(g+1)+r'}{'+['Geography and classification','Bins and readings','Fleet and employees','Staff subtypes and fuel','Repairs and route planning','Schedules, trips and pickups','Facilities and intake','Processing and residents','Requests and history','Access and verification','Audit records'][g]+'}')
 out.append(r'{\small PK = primary key. FK = foreign key. UQ = unique index member. Keys may span several fields.\\Null indicates whether a value may be absent.}\par')
 for ix in group:
    t=order[ix-1]
    out.append(r'\sub{'+str(ix)+r'\quad '+esc(t)+r'}{\fontsize{9.2}{10.9}\selectfont\renewcommand{\arraystretch}{1.12}\begin{tabularx}{\linewidth}{@{}p{38mm}p{28mm}p{7mm}p{14mm}>{\raggedright\arraybackslash}X@{}}\toprule Field & SQL type & Null & Key & Reference, rule or meaning\\\midrule')
    for name,col,typ,n,pr,sc,null,ident,default,calc,ref,rc,key in fields:
        if name!=t:continue
        if typ in ['nvarchar','varchar','varbinary','char','nchar']:typ+='('+('max' if n<0 else str(n//2 if typ.startswith('n') else n))+')'
        if typ in ['numeric','decimal']:typ+=f'({pr},{sc})'
        if typ in ['datetime2','time']:typ+=f'({sc})'
        key=(key or '').replace(',UQ','')+(' FK' if ref else '')
        txt=notes.get((t,col),'')
        txt=re.sub(r' \(SRS\.md[^)]*\)|, see 10_.*| per SRS .*| under SRS.*| \(the 5 categories.*|; note: even.*|\. Established by.*','',txt)
        if ref:txt=ref+'.'+rc
        elif ident:txt='Generated identifier'
        elif calc:txt={'net_weight_kg':'Gross less tare weight','accepted_weight_kg':'Net less rejected weight','total_cost_egp':'Liters multiplied by price per liter','sla_due_at':'Submission time plus the priority allowance','is_sla_met':'Whether resolution occurred by the deadline'}.get(col,'Calculated by SQL Server')
        elif default:txt='Default '+default.replace("N'","'")+'. '+txt
        if not txt.strip():txt=col.replace('_',' ').capitalize()
        def wrap(a):return esc(a).replace(r'\_',r'\_\allowbreak{}')
        out.append(' & '.join(map(wrap,[col,typ,'Yes' if null else 'No',key,txt]))+r'\\')
    out.append(r'\bottomrule\end{tabularx}}\par')
out.append(r'\sub{Reading composite keys}A primary key marked on more than one row identifies a record only when the marked fields are combined. The same field can also reference an owner. For example, the trip and bin together identify a pickup. Neither column is unique on its own.')
out.append(r'\sub{Composite key reference}\begin{tabularx}{\linewidth}{@{}p{67mm}X@{}}\toprule Table & Primary key fields\\\midrule')
for t in order:
    pk=[x[1] for x in fields if x[0]==t and 'PK' in (x[-1] or '')]
    if len(pk)>1:out.append(esc(t)+' & '+esc(', '.join(pk))+r'\\')
out.append(r'\bottomrule\end{tabularx}\sub{Reading units and dates}Field names ending in \texttt{\_kg} use kilograms. Distances use centimeters or kilometers as indicated. The suffix \texttt{\_pct} indicates a percentage. Amounts marked \texttt{\_egp} use Egyptian pounds. A missing deletion timestamp identifies a record that has not been soft deleted.')
save('dictionary')
