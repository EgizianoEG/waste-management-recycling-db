import re,sys,os

cat=open('12_entity_catalog_28.md',encoding='utf-8').read()
mp =open('09_er_to_rm_mapping_28.md',encoding='utf-8').read()
pr =open('10_normalization_proof_28.md',encoding='utf-8').read()

cat_ents=[m.group(1) for m in re.finditer(r'^#### \d+\. `([a-z_]+)`',cat,re.M)]
mp_ents=[m.group(2).lower() for m in re.finditer(r'^\| (\d+) \| ([A-Z_]+) \|',
          mp[mp.index('## 8. Final relational'):mp.index('## 9. Integrity')],re.M)]
pr_ents=[m.group(1) for m in re.finditer(r'^\| \d+ \| ([a-z_]+) \|',
          pr[pr.index('## 6. Summary matrix'):pr.index('**Overall verdict.**')],re.M)]

print("catalog entities :",len(cat_ents))
print("mapping relations:",len(mp_ents))
print("proof matrix rows:",len(pr_ents))
ok=True
for name,lst in [("mapping",mp_ents),("proof",pr_ents)]:
    miss=set(cat_ents)-set(lst); extra=set(lst)-set(cat_ents)
    if miss or extra:
        ok=False
        print(f"  {name}: missing {sorted(miss)}  extra {sorted(extra)}")
    else:
        print(f"  {name}: exact match with catalog")
sys.exit(0 if ok else 1)
