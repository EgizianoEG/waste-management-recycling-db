# -*- coding: utf-8 -*-
"""Generate the BEFORE->AFTER normalization strips. Fix list is cross-checked
against section 7.1 of 10_normalization_proof_28.md at build time."""
import re, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

SHEET = sys.argv[1] if len(sys.argv)>1 else 'all'
RED, ORANGE, BLUE, GREEN = '#B00020', '#E65100', '#1565C0', '#2E7D32'
REDL, ORANGEL, BLUEL = '#FFCDD2', '#FFE0B2', '#BBDEFB'

# Each FIXES entry is a 7-tuple:
#   (fix_no, table_name, nf_label, header_color, highlight_color, before_rows, after_cells)
# where each item in before_rows is (html_text, is_highlighted) and each item in
# after_cells is (html_text, is_new_or_extracted_table).
FIXES = [
 (1,'smart_bin','1NF',RED,REDL,
  [('<U>bin_id</U>, bin_code, capacity_liters, current_fill_pct',0),
   ('<B>readings_json</B> = [{t, fill}, {t, fill}, &#8230;]',1)],
  [('smart_bin<BR/><U>bin_id</U>, bin_code, capacity_liters, current_fill_pct',0),
   ('bin_sensor_reading <I>(weak)</I><BR/><U>bin_id</U>, <U>reading_at</U>*, fill_pct, battery_pct, &#8230;',1)]),
 (2,'truck','1NF',RED,REDL,
  [('<U>truck_id</U>, plate_number, max_payload_kg',0),
   ('<B>allowed_stream_codes</B> = "GEN,REC,ORG"',1)],
  [('truck<BR/><U>truck_id</U>, plate_number, max_payload_kg',0),
   ('truck_stream_compatibility <I>(M:N)</I><BR/><U>truck_id</U>, <U>waste_stream_id</U>',1)]),
 (3,'collection_route','1NF',RED,REDL,
  [('<U>route_id</U>, route_name, zone_id',0),
   ('<B>bin_ids_sequence</B> = "12,17,23,41"',1)],
  [('collection_route<BR/><U>route_id</U>, route_name, zone_id',0),
   ('route_bin_stop <I>(M:N)</I><BR/><U>route_id</U>, <U>bin_id</U>, stop_sequence,<BR/>estimated_service_min, arm_side',1)]),
 (4,'collection_trip','UNF &#8594; 1NF',RED,REDL,
  [('<U>trip_id</U>, route_id, truck_id, trip_date',0),
   ('<B>pickup_1_bin_id, pickup_1_weight</B>',1),
   ('<B>pickup_2_bin_id, pickup_2_weight</B>',1),
   ('<B>&#8230; up to pickup_20</B>',1)],
  [('collection_trip<BR/><U>trip_id</U>, route_id, truck_id, trip_date',0),
   ('trip_bin_pickup <I>(M:N)</I><BR/><U>trip_id</U>, <U>bin_id</U>, pickup_sequence, picked_at,<BR/>pre_fill_pct, lifted_weight_kg, outcome',1)]),
 (5,'trip_bin_pickup','2NF',BLUE,BLUEL,
  [('<U>trip_id</U>, <U>bin_id</U>, picked_at, lifted_weight_kg, outcome',0),
   ('<B>trip_date, truck_plate</B><BR/><FONT POINT-SIZE="10">{trip_id} &#8594; trip_date &#160;&#160;PARTIAL dependency</FONT>',1),
   ('<B>bin_code, bin_zone_id</B><BR/><FONT POINT-SIZE="10">{bin_id} &#8594; bin_code &#160;&#160;PARTIAL dependency</FONT>',1)],
  [('trip_bin_pickup<BR/><U>trip_id</U>, <U>bin_id</U>,<BR/>picked_at, lifted_weight_kg, outcome<BR/><FONT POINT-SIZE="10">every non-prime now FULLY dependent on the whole key</FONT>',0),
   ('collection_trip <I>(already exists)</I><BR/><U>trip_id</U>, trip_date, truck_id<BR/><BR/>smart_bin <I>(already exists)</I><BR/><U>bin_id</U>, bin_code, zone_id',1)]),
 (6,'collection_trip','3NF transitive',ORANGE,ORANGEL,
  [('<U>trip_id</U>, truck_id, trip_date',0),
   ('<B>truck_plate, truck_max_payload</B><BR/><FONT POINT-SIZE="10">trip_id &#8594; truck_id &#8594; truck_plate</FONT>',1)],
  [('collection_trip<BR/><U>trip_id</U>, <I>truck_id</I>, trip_date',0),
   ('truck <I>(already exists)</I><BR/><U>truck_id</U>, plate_number, max_payload_kg',1)]),
 (7,'processing_batch','UNF &#8594; 1NF',RED,REDL,
  [('<U>batch_id</U>, center_id, batch_status',0),
   ('<B>output_1_grade, output_1_weight</B>',1),
   ('<B>&#8230; up to output_5</B>',1)],
  [('processing_batch<BR/><U>batch_id</U>, center_id, batch_status',0),
   ('processed_material_output <I>(weak)</I><BR/><U>batch_id</U>, <U>output_line_no</U>*, material_grade,<BR/>disposition_type, output_weight_kg, purity_pct',1)]),
 (8,'citizen','1NF',RED,REDL,
  [('<U>citizen_id</U>, first_name, last_name',0),
   ('<B>phones</B> = "01012345678, 01198765432"',1)],
  [('citizen<BR/><U>citizen_id</U>, first_name, last_name, <B>phone</B><BR/><FONT POINT-SIZE="10">One phone per citizen by design.<BR/>For multiple numbers, use a separate relation:<BR/>citizen_phone(<U>citizen_id</U>, <U>phone</U>)</FONT>',0)]),
 (9,'employee','NULL anomaly / EER',ORANGE,ORANGEL,
  [('<U>employee_id</U>, first_name, last_name, role_discriminator, salary_egp',0),
   ('<B>license_number, license_class, license_expiry_date,<BR/>is_hazmat_certified, medical_cert_expiry_date</B> &#160;(NULL for 85%)',1),
   ('<B>certification_code, cert_expiry_date</B> &#160;(NULL for 95%)',1)],
  [('employee<BR/><U>employee_id</U>, first_name, last_name,<BR/>role_discriminator, salary_egp',0),
   ('driver <I>(subtype)</I><BR/><U>employee_id</U> PK+FK, license_number,<BR/>license_class, license_expiry_date,<BR/>is_hazmat_certified, medical_cert_expiry_date',1),
   ('facility_inspector <I>(subtype)</I><BR/><U>employee_id</U> PK+FK, center_id,<BR/>certification_code, cert_expiry_date',1)]),
 (10,'service_request','history loss',ORANGE,ORANGEL,
  [('<U>request_id</U>, citizen_id, status',0),
   ('<B>previous_status</B> &#160;(one slot only, no audit trail)',1)],
  [('service_request<BR/><U>request_id</U>, citizen_id, status',0),
   ('request_status_history <I>(weak)</I><BR/><U>request_id</U>, <U>history_seq_no</U>*, status_from, status_to,<BR/>changed_at, actor_user_id, note',1)]),
 (11,'service_request','3NF derived (retained)',ORANGE,ORANGEL,
  [('<U>request_id</U>, submitted_at, priority, resolved_at',0),
   ('<B>sla_due_at, is_sla_met</B> &#160;writable, can diverge',1)],
  [('service_request<BR/><U>request_id</U>, submitted_at, priority, resolved_at,<BR/><B>sla_due_at</B> AS DATEADD(hour, CASE priority &#8230; END, submitted_at) <B>PERSISTED</B>,<BR/><B>is_sla_met</B> AS CAST(CASE WHEN resolved_at IS NULL THEN NULL<BR/>WHEN resolved_at &lt;= deadline THEN 1 ELSE 0 END AS BIT)<BR/><B>PERSISTED</B> (deadline expression inlined)<BR/><FONT POINT-SIZE="10">Base-column expressions inline the deadline.<BR/>NULL while unresolved.</FONT>',0)]),
 (12,'fuel_log','3NF derived (retained)',ORANGE,ORANGEL,
  [('<U>fuel_log_id</U>, truck_id, liters_dispensed, unit_price_egp',0),
   ('<B>total_cost_egp</B> &#160;plain writable',1)],
  [('fuel_log<BR/><U>fuel_log_id</U>, truck_id, liters_dispensed, unit_price_egp,<BR/><B>total_cost_egp</B> AS CAST(liters_dispensed * unit_price_egp AS DECIMAL(12,2)) <B>PERSISTED</B>',0)]),
 (13,'intake_load','3NF derived (retained)',ORANGE,ORANGEL,
  [('<U>intake_load_id</U>, gross_weight_kg, tare_weight_kg, rejected_weight_kg',0),
   ('<B>net_weight_kg, accepted_weight_kg</B> &#160;plain writable',1)],
  [('intake_load<BR/><U>intake_load_id</U>, gross_weight_kg, tare_weight_kg, rejected_weight_kg,<BR/><B>net_weight_kg</B> AS (gross &#8722; tare) <B>PERSISTED</B>,<BR/><B>accepted_weight_kg</B> AS (gross &#8722; tare &#8722; rejected) <B>PERSISTED</B><BR/><FONT POINT-SIZE="10">Both expressions use base columns.</FONT>',0)]),
 (14,'user_account','history loss',ORANGE,ORANGEL,
  [('<U>user_account_id</U>, username, password_hash',0),
   ('<B>last_otp_hash, last_otp_expires, otp_attempt_count</B><BR/><FONT POINT-SIZE="10">Latest OTP only, no rate-limit history.</FONT>',1)],
  [('user_account<BR/><U>user_account_id</U>, username, password_hash',0),
   ('otp_verification <I>(weak)</I><BR/><U>user_account_id</U>, <U>otp_seq_no</U>*, purpose, code_hash,<BR/>expires_at, consumed_at, attempt_count',1)]),
]

# Brief rationale for every example, including deliberately retained dependencies.
RATIONALE = {
    1: 'One reading per owner and timestamp makes each observation atomic and queryable.',
    2: 'One truck/stream pair per row prevents CSV parsing and enforces valid streams.',
    3: 'One route/bin pair per row preserves order through stop_sequence.',
    4: 'One trip/bin pair per row removes the arbitrary pickup-count limit.',
    5: 'Trip and bin properties depend on only part of the composite key. Move them to their owner relations.',
    6: 'trip_id determines truck_id, which determines truck details. Store those details once in truck.',
    7: 'One output line per batch replaces a fixed-size repeating group.',
    8: 'A single phone value satisfies atomicity under the chosen one-phone business rule.',
    9: 'Move role-specific attributes to disjoint shared-key subtypes to reduce irrelevant NULL values.',
    10: 'One history row per transition preserves the full sequence of status changes.',
    11: 'The SLA dependency remains. PERSISTED computation enforces the deadline and outcome from base data.',
    12: 'The cost dependency remains. PERSISTED computation keeps cost consistent with liters and unit price.',
    13: 'Weight dependencies remain. PERSISTED expressions keep net and accepted weights consistent.',
    14: 'One challenge per account and sequence preserves expiry and attempt history.',
}
PURPLE = '#6A1B9A'


def left(text):
    """Keep explanatory lines aligned within Graphviz HTML cells."""
    return text.replace('<BR/>', '<BR ALIGN="LEFT"/>')


def row(text, highlighted=False, color='white'):
    bg = ' BGCOLOR="%s"' % color if highlighted else ''
    return '<TR><TD ALIGN="LEFT" BALIGN="LEFT"%s>%s</TD></TR>' % (bg, left(text))


def card(title, color, rows, highlight, width):
    header = ('<TR><TD WIDTH="%d" ALIGN="LEFT" BGCOLOR="%s">'
              '<FONT COLOR="white"><B>%s</B></FONT></TD></TR>') % (width, color, title)
    return ('<TABLE BORDER="0" CELLBORDER="1" CELLSPACING="0" CELLPADDING="4" WIDTH="%d">'
            % width + header + ''.join(row(t, hi, highlight) for t, hi in rows) + '</TABLE>')


def legend():
    return (
        '<TABLE BORDER="0" CELLBORDER="0" CELLSPACING="3" CELLPADDING="5">'
        '<TR><TD BGCOLOR="#FFCDD2">1NF / repeating groups</TD>'
        '<TD BGCOLOR="#BBDEFB">2NF / partial FD</TD>'
        '<TD BGCOLOR="#FFE0B2">3NF / structural anomaly</TD>'
        '<TD BGCOLOR="#E8F5E9">Corrected structure</TD>'
        '<TD BGCOLOR="#F3E5F5">Retained FD</TD></TR>'
        '<TR><TD COLSPAN="5" ALIGN="LEFT">FD = functional dependency. * = partial key of a weak entity.</TD></TR>'
        '</TABLE>'
    )


SEL = FIXES if SHEET == 'all' else ([f for f in FIXES if f[0] <= 7] if SHEET == '1' else [f for f in FIXES if f[0] > 7])
caption = 'Cases 1–14' if SHEET == 'all' else ('Cases 1–7 | Sheet 1 of 2' if SHEET == '1' else 'Cases 8–14 | Sheet 2 of 2')
L = [
    '// GENERATED by build/normgen.py - do not hand-edit',
    'digraph NormalizationFixes {',
    '  graph [fontname="Helvetica", fontsize=18, labelloc="t", labeljust="l",',
    '         pad=0.18, margin=0,',
    '         label=<<TABLE BORDER="0" CELLBORDER="0" CELLPADDING="0"><TR><TD ALIGN="LEFT"><B>Normalization and design corrections</B></TD></TR><TR><TD ALIGN="LEFT">'
    '<FONT POINT-SIZE="12">%s</FONT></TD></TR></TABLE>>];' % caption,
    '  node [fontname="Helvetica", fontsize=11, shape=plain];',
    '  corrections [label=<',
    '    <TABLE BORDER="0" CELLBORDER="0" CELLSPACING="5" CELLPADDING="2">',
    '      <TR><TD COLSPAN="2" ALIGN="LEFT">%s</TD></TR>' % legend(),
]
if SHEET != '1':
    L.append('      <TR><TD COLSPAN="2" ALIGN="LEFT" BGCOLOR="#F3E5F5">'
             'Cases 11–13 retain a real 3NF violation. PERSISTED computation closes the write path. '
             'The functional dependency remains.</TD></TR>')

for no, tbl, nf, col, hicol, before, after in SEL:
    retained = no in (11, 12, 13)
    result_color = PURPLE if retained else GREEN
    title = 'Case %d | %s | %s' % (no, tbl, nf)
    L.extend([
        '      <TR><TD COLSPAN="2" ALIGN="LEFT" BGCOLOR="#E9EDF2">'
        '<FONT POINT-SIZE="12"><B>%s</B></FONT></TD></TR>' % title,
        '      <TR><TD ALIGN="LEFT" VALIGN="TOP">%s</TD>'
        '<TD ALIGN="LEFT" VALIGN="TOP">%s</TD></TR>' %
        (card('BEFORE', col, before, hicol, 380),
         card('AFTER', result_color, after, '#F4F8F5', 520)),
        '      <TR><TD COLSPAN="2" ALIGN="LEFT" BGCOLOR="%s">'
        '<FONT POINT-SIZE="11"><B>Rationale.</B> %s</FONT></TD></TR>' %
        ('#F3E5F5' if retained else '#F4F6F8', RATIONALE[no]),
    ])
L.extend(['    </TABLE>', '  >];', '}'])
fn = 'build/out_norm.dot' if SHEET == 'all' else 'build/out_norm_s%s.dot' % SHEET
open(fn, 'w', encoding='utf-8').write('\n'.join(L))
print('wrote %s with %d fixes' % (fn, len(SEL)))
# Cross-check fix numbers against the normalization proof table (§7.1) so they cannot drift.
pr = open('10_normalization_proof_28.md', encoding='utf-8').read()
blk = pr[pr.index('### 7.1 Violations'):pr.index('#### 7.1a')]
pnos = [int(x) for x in re.findall(r'^\| \*{0,2}(\d+)\*{0,2} \|', blk, re.M)]
gnos = [f[0] for f in FIXES]
print('proof  fix numbers:', pnos)
print('diagram fix numbers:', gnos)
print('MATCH' if pnos == gnos else '*** MISMATCH ***')
sys.exit(0 if pnos == gnos else 1)
