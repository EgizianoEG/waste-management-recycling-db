# -*- coding: utf-8 -*-
"""Generate the BEFORE->AFTER normalization strips. Fix list is cross-checked
against section 7.1 of 10_normalization_proof_28.md at build time."""
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SHEET = sys.argv[1] if len(sys.argv)>1 else 'all'
RED, ORANGE, BLUE, GREEN = '#B00020', '#E65100', '#1565C0', '#2E7D32'
REDL, ORANGEL, BLUEL = '#FFCDD2', '#FFE0B2', '#BBDEFB'

# Each FIXES entry is an 8-tuple:
#   (fix_no, table_name, nf_label, header_color, highlight_color, before_rows, after_cells, arrow_label)
# where each item in before_rows is (html_text, is_highlighted) and each item in
# after_cells is (html_text, is_new_or_extracted_table).
FIXES = [
 (1,'smart_bin','1NF',RED,REDL,
  [('<U>bin_id</U>, bin_code, capacity_liters, current_fill_pct',0),
   ('<B>readings_json</B> = [{t, fill}, {t, fill}, &#8230;]',1)],
  [('smart_bin<BR/><U>bin_id</U>, bin_code, capacity_liters, current_fill_pct',0),
   ('bin_sensor_reading <I>(weak)</I><BR/><U>bin_id</U>, <U>reading_at</U>*, fill_pct, battery_pct, &#8230;',1)],
  '1NF<BR/>extract<BR/>weak entity'),
 (2,'truck','1NF',RED,REDL,
  [('<U>truck_id</U>, plate_number, max_payload_kg',0),
   ('<B>allowed_stream_codes</B> = "GEN,REC,ORG"',1)],
  [('truck<BR/><U>truck_id</U>, plate_number, max_payload_kg',0),
   ('truck_stream_compatibility <I>(M:N)</I><BR/><U>truck_id</U>, <U>waste_stream_id</U>',1)],
  '1NF<BR/>extract<BR/>junction'),
 (3,'collection_route','1NF',RED,REDL,
  [('<U>route_id</U>, route_name, zone_id',0),
   ('<B>bin_ids_sequence</B> = "12,17,23,41"',1)],
  [('collection_route<BR/><U>route_id</U>, route_name, zone_id',0),
   ('route_bin_stop <I>(M:N)</I><BR/><U>route_id</U>, <U>bin_id</U>, stop_sequence,<BR/>estimated_service_min, arm_side',1)],
  '1NF<BR/>extract<BR/>ordered M:N'),
 (4,'collection_trip','UNF &#8594; 1NF',RED,REDL,
  [('<U>trip_id</U>, route_id, truck_id, trip_date',0),
   ('<B>pickup_1_bin_id, pickup_1_weight</B>',1),
   ('<B>pickup_2_bin_id, pickup_2_weight</B>',1),
   ('<B>&#8230; up to pickup_20</B>',1)],
  [('collection_trip<BR/><U>trip_id</U>, route_id, truck_id, trip_date',0),
   ('trip_bin_pickup <I>(M:N)</I><BR/><U>trip_id</U>, <U>bin_id</U>, pickup_sequence, picked_at,<BR/>pre_fill_pct, lifted_weight_kg, outcome',1)],
  'UNF&#8594;1NF<BR/>extract<BR/>junction'),
 (5,'trip_bin_pickup','2NF',BLUE,BLUEL,
  [('<U>trip_id</U>, <U>bin_id</U>, picked_at, lifted_weight_kg, outcome',0),
   ('<B>trip_date, truck_plate</B><BR/><FONT POINT-SIZE="8">{trip_id} &#8594; trip_date &#160;&#160;PARTIAL dependency</FONT>',1),
   ('<B>bin_code, bin_zone_id</B><BR/><FONT POINT-SIZE="8">{bin_id} &#8594; bin_code &#160;&#160;PARTIAL dependency</FONT>',1)],
  [('trip_bin_pickup<BR/><U>trip_id</U>, <U>bin_id</U>,<BR/>picked_at, lifted_weight_kg, outcome<BR/><FONT POINT-SIZE="8">every non-prime now FULLY dependent on the whole key</FONT>',0),
   ('collection_trip <I>(already exists)</I><BR/><U>trip_id</U>, trip_date, truck_id<BR/><BR/>smart_bin <I>(already exists)</I><BR/><U>bin_id</U>, bin_code, zone_id',1)],
  '2NF<BR/>remove<BR/>PARTIAL<BR/>dependency'),
 (6,'collection_trip','3NF transitive',ORANGE,ORANGEL,
  [('<U>trip_id</U>, truck_id, trip_date',0),
   ('<B>truck_plate, truck_max_payload</B><BR/><FONT POINT-SIZE="8">trip_id &#8594; truck_id &#8594; truck_plate</FONT>',1)],
  [('collection_trip<BR/><U>trip_id</U>, <I>truck_id</I>, trip_date',0),
   ('truck <I>(already exists)</I><BR/><U>truck_id</U>, plate_number, max_payload_kg',1)],
  '3NF<BR/>remove<BR/>TRANSITIVE<BR/>dependency'),
 (7,'processing_batch','UNF &#8594; 1NF',RED,REDL,
  [('<U>batch_id</U>, center_id, batch_status',0),
   ('<B>output_1_grade, output_1_weight</B>',1),
   ('<B>&#8230; up to output_5</B>',1)],
  [('processing_batch<BR/><U>batch_id</U>, center_id, batch_status',0),
   ('processed_material_output <I>(weak)</I><BR/><U>batch_id</U>, <U>output_line_no</U>*, material_grade,<BR/>disposition_type, output_weight_kg, purity_pct',1)],
  'UNF&#8594;1NF<BR/>extract<BR/>weak entity'),
 (8,'citizen','1NF',RED,REDL,
  [('<U>citizen_id</U>, first_name, last_name',0),
   ('<B>phones</B> = "01012345678, 01198765432"',1)],
  [('citizen<BR/><U>citizen_id</U>, first_name, last_name, <B>phone</B><BR/><FONT POINT-SIZE="8">single-valued by decision &#183; ERD draws a PLAIN oval, not a double oval<BR/>keeping it multivalued would oblige citizen_phone(<U>citizen_id</U>, <U>phone</U>) &#8212; Lecture 5 Step 6</FONT>',0)],
  '1NF<BR/>atomize'),
 (9,'employee','NULL anomaly / EER',ORANGE,ORANGEL,
  [('<U>employee_id</U>, first_name, last_name, role_discriminator, salary_egp',0),
   ('<B>license_number, license_class, license_expiry_date,<BR/>is_hazmat_certified, medical_cert_expiry_date</B> &#160;(NULL for 85%)',1),
   ('<B>certification_code, cert_expiry_date</B> &#160;(NULL for 95%)',1)],
  [('employee<BR/><U>employee_id</U>, first_name, last_name,<BR/>role_discriminator, salary_egp',0),
   ('driver <I>(subtype)</I><BR/><U>employee_id</U> PK+FK, license_number,<BR/>license_class, expiry, is_hazmat_certified',1),
   ('facility_inspector <I>(subtype)</I><BR/><U>employee_id</U> PK+FK, center_id,<BR/>certification_code, cert_expiry_date',1)],
  'EER<BR/>disjoint<BR/>specialization'),
 (10,'service_request','data loss',ORANGE,ORANGEL,
  [('<U>request_id</U>, citizen_id, status',0),
   ('<B>previous_status</B> &#160;(one slot only &#8212; no audit trail)',1)],
  [('service_request<BR/><U>request_id</U>, citizen_id, status',0),
   ('request_status_history <I>(weak)</I><BR/><U>request_id</U>, <U>history_seq_no</U>*, status_from, status_to,<BR/>changed_at, actor_user_id, note',1)],
  'audit<BR/>extract<BR/>weak entity'),
 (11,'service_request','3NF derived &#8212; RETAINED',ORANGE,ORANGEL,
  [('<U>request_id</U>, submitted_at, priority, resolved_at',0),
   ('<B>sla_due_at, is_sla_met</B> &#160;plain writable &#8212; can diverge',1)],
  [('service_request<BR/><U>request_id</U>, submitted_at, priority, resolved_at,<BR/><B>sla_due_at</B> AS DATEADD(hour, CASE priority &#8230; END, submitted_at) <B>PERSISTED</B>,<BR/><B>is_sla_met</B> AS CAST(CASE WHEN resolved_at IS NULL THEN NULL WHEN resolved_at &lt;= &#8249;inlined&#8250; THEN 1 ELSE 0 END AS BIT) <B>PERSISTED</B><BR/><FONT POINT-SIZE="8">SRS.md &#167;5 BR-05: base columns inlined (no computed-to-computed refs); NULL while unresolved</FONT>',0)],
  '<FONT COLOR="#6A1B9A">write path<BR/>closed<BR/>FD REMAINS</FONT>'),
 (12,'fuel_log','3NF derived &#8212; RETAINED',ORANGE,ORANGEL,
  [('<U>fuel_log_id</U>, truck_id, liters_dispensed, unit_price_egp',0),
   ('<B>total_cost_egp</B> &#160;plain writable',1)],
  [('fuel_log<BR/><U>fuel_log_id</U>, truck_id, liters_dispensed, unit_price_egp,<BR/><B>total_cost_egp</B> AS CAST(liters_dispensed * unit_price_egp AS DECIMAL(12,2)) <B>PERSISTED</B>',0)],
  '<FONT COLOR="#6A1B9A">write path<BR/>closed<BR/>FD REMAINS</FONT>'),
 (13,'intake_load','3NF derived &#8212; RETAINED',ORANGE,ORANGEL,
  [('<U>intake_load_id</U>, gross_weight_kg, tare_weight_kg, rejected_weight_kg',0),
   ('<B>net_weight_kg, accepted_weight_kg</B> &#160;plain writable',1)],
  [('intake_load<BR/><U>intake_load_id</U>, gross_weight_kg, tare_weight_kg, rejected_weight_kg,<BR/><B>net_weight_kg</B> AS (gross &#8722; tare) <B>PERSISTED</B>,<BR/><B>accepted_weight_kg</B> AS (gross &#8722; tare &#8722; rejected) <B>PERSISTED</B><BR/><FONT POINT-SIZE="8">written from base columns, never from net_weight_kg &#8212; SRS.md &#167;5 BR-05</FONT>',0)],
  '<FONT COLOR="#6A1B9A">write path<BR/>closed<BR/>FD REMAINS</FONT>'),
 (14,'user_account','data loss',ORANGE,ORANGEL,
  [('<U>user_account_id</U>, username, password_hash',0),
   ('<B>last_otp_hash, last_otp_expires, otp_attempt_count</B><BR/><FONT POINT-SIZE="8">latest OTP only &#8212; rate-limit forensics impossible</FONT>',1)],
  [('user_account<BR/><U>user_account_id</U>, username, password_hash',0),
   ('otp_verification <I>(weak)</I><BR/><U>user_account_id</U>, <U>otp_seq_no</U>*, purpose, code_hash,<BR/>expires_at, consumed_at, attempt_count',1)],
  'audit<BR/>extract<BR/>weak entity'),
]

def cell(text, hi, hicol):
    bg = ' BGCOLOR="%s"' % hicol if hi else ''
    return '<TR><TD ALIGN="LEFT"%s>%s</TD></TR>' % (bg, text)

def card(title, colour, rows, hicol, span=1):
    out = ['<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3">']
    out.append('<TR><TD BGCOLOR="%s" COLSPAN="%d"><FONT COLOR="white" POINT-SIZE="10"><B>%s</B></FONT></TD></TR>'
               % (colour, span, title))
    for t, hi in rows: out.append(cell(t, hi, hicol))
    out.append('</TABLE>')
    return ''.join(out)

def after_card(cells, hicol):
    n = len(cells)
    out = ['<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="3">']
    out.append('<TR><TD BGCOLOR="%s" COLSPAN="%d"><FONT COLOR="white" POINT-SIZE="10"><B>AFTER</B></FONT></TD></TR>' % (GREEN, n))
    row = ''.join('<TD ALIGN="LEFT"%s>%s</TD>' % (' BGCOLOR="#FFF2CC"' if hi else '', t) for t, hi in cells)
    out.append('<TR>%s</TR>' % row)
    out.append('</TABLE>')
    return ''.join(out)

L = ['// GENERATED by build/normgen.py - do not hand-edit',
     '// Companion to 10_normalization_proof_28.md section 7.1 (fix numbering is identical)',
     'digraph NormalizationFixes {', '  rankdir=TB;',
     '  graph [fontname="Helvetica", fontsize=16, labelloc="t", labeljust="c",',
     '         nodesep=0.22, ranksep=0.40, pad=0.3, margin=0.2,',
     '         label=<<B>Normalization &#8212; all 14 BEFORE &#8594; AFTER fixes</B><BR/>',
     '                <FONT POINT-SIZE="11"><FONT COLOR="%s">RED = 1NF / UNF break</FONT> &#183; '
     '<FONT COLOR="%s">BLUE = 2NF partial dependency</FONT><BR/>'
     '<FONT COLOR="%s">ORANGE = 3NF transitive, NULL anomaly or data loss</FONT></FONT><BR/>'
     % (RED, BLUE, ORANGE),
     '                <FONT POINT-SIZE="11" COLOR="#6A1B9A">Fixes 11&#8211;13 identify a real 3NF violation<BR/>'
     'and KEEP the column as a PERSISTED computed column.<BR/>'
     'The functional dependency remains; only the write path is closed.<BR/>'
     'They are NOT strict-3NF fixes &#8212; see &#167;5.3 of the proof.</FONT><BR/>',
     '                <FONT POINT-SIZE="10" COLOR="#555555">* = partial key of a weak entity<BR/>'
     'Companion to 10_normalization_proof_28.md &#167;7.1</FONT>>];',
     '  node [fontname="Helvetica", fontsize=9, shape=plaintext];',
     '  edge [fontname="Helvetica-Bold", fontsize=10, penwidth=1.6, arrowsize=0.8];', '']
SEL = FIXES if SHEET=='all' else ([f for f in FIXES if f[0]<=7] if SHEET=='1' else [f for f in FIXES if f[0]>7])
for no, tbl, nf, col, hicol, before, after, elab in SEL:
    L.append('  subgraph cluster_f%d {' % no)
    L.append('    label=<<B>Fix %d &#183; %s &#183; %s</B>>; labeljust="l"; style="rounded,filled"; '
             'fillcolor="#FAFAFA"; color="#CCCCCC"; fontsize=11; margin=14;' % (no, nf, tbl))
    L.append('    {rank=same;')
    L.append('    b%d [label=<%s>];' % (no, card('%s &#183; BEFORE' % tbl, col, before, hicol)))
    L.append('    a%d [label=<%s>];' % (no, after_card(after, hicol)))
    L.append('    b%d -> a%d [label=<%s>, color="%s", fontcolor="%s"];' % (no, no, elab, col, col))
    L.append('    }')
    L.append('  }')
L.append('')
L.append('  // invisible chain stacks the strips top-to-bottom')
L.append('  edge [style=invis, penwidth=0, arrowhead=none, minlen=1];')
L.append('  ' + ' '.join('b%d -> b%d;' % (SEL[i][0], SEL[i+1][0]) for i in range(len(SEL)-1)))
L.append('}')
fn='build/out_norm.dot' if SHEET=='all' else 'build/out_norm_s%s.dot'%SHEET
open(fn,'w',encoding='utf-8').write('\n'.join(L))
print('wrote %s with %d fixes' % (fn,len(SEL)))

# Cross-check fix numbers against the normalization proof table (§7.1) so they cannot drift.
pr = open('10_normalization_proof_28.md', encoding='utf-8').read()
blk = pr[pr.index('### 7.1 Violations'):pr.index('#### 7.1a')]
pnos = [int(x) for x in re.findall(r'^\| \*{0,2}(\d+)\*{0,2} \|', blk, re.M)]
gnos = [f[0] for f in FIXES]
print('proof  fix numbers:', pnos)
print('diagram fix numbers:', gnos)
print('MATCH' if pnos == gnos else '*** MISMATCH ***')
sys.exit(0 if pnos == gnos else 1)
