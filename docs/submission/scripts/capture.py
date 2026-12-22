"""Execute the repository's read-only reports against local SQL Server."""
from pathlib import Path
import pyodbc, json
SCRIPTS_DIR = Path(__file__).resolve().parent
DATA_DIR = SCRIPTS_DIR.parent / 'data'
REPO_ROOT = SCRIPTS_DIR.parents[2]
DATA_DIR.mkdir(parents=True, exist_ok=True)
db=pyodbc.connect('DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=WasteManagementDB;Trusted_Connection=yes',timeout=5)
c=db.cursor()
print(c.execute("select @@version, getdate()").fetchone())
results={}
for path in sorted((REPO_ROOT / 'database/06_reports_dql').glob('rpt_*.sql')):
    c.execute(path.read_text(encoding='utf-8-sig'))
    rows=c.fetchall()
    names=[f[0] for f in c.description]
    print(path.stem,len(rows),names,list(rows[0]) if rows else [])
    results[path.stem[-2:]]=dict(columns=names,count=len(rows),rows=[list(r) for r in rows])
(DATA_DIR / 'outputs.json').write_text(json.dumps(results,default=str,indent=2),encoding='utf8')
db.rollback()
# Read the deployed field definitions, including computed expressions and keys.
c.execute("""SELECT t.name, c.name, ty.name, c.max_length,c.precision,c.scale,c.is_nullable,c.is_identity,
dc.definition,cc.definition,rt.name,rc.name,
(SELECT STRING_AGG(CASE WHEN i.is_primary_key=1 THEN 'PK' ELSE 'UQ' END,',')
 FROM sys.indexes i JOIN sys.index_columns ic ON ic.object_id=i.object_id AND ic.index_id=i.index_id
 WHERE i.object_id=t.object_id AND ic.column_id=c.column_id AND i.is_unique=1 AND ic.key_ordinal>0)
FROM sys.tables t JOIN sys.columns c ON t.object_id=c.object_id JOIN sys.types ty ON ty.user_type_id=c.user_type_id
LEFT JOIN sys.default_constraints dc ON dc.object_id=c.default_object_id
LEFT JOIN sys.computed_columns cc ON cc.object_id=t.object_id AND cc.column_id=c.column_id
LEFT JOIN sys.foreign_key_columns f ON f.parent_object_id=t.object_id AND f.parent_column_id=c.column_id
LEFT JOIN sys.tables rt ON rt.object_id=f.referenced_object_id
LEFT JOIN sys.columns rc ON rc.object_id=rt.object_id AND rc.column_id=f.referenced_column_id
WHERE t.schema_id=SCHEMA_ID('dbo') ORDER BY t.name,c.column_id""")
cols=[list(r) for r in c.fetchall()]
print(len(cols),len(set(r[0] for r in cols)))
(DATA_DIR / 'fields.json').write_text(json.dumps(cols,indent=1),encoding='utf8')
