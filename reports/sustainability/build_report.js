// Builds the Team C Sustainability Report (Annex I of the MTP F26 rules) as a Word file.
//   npm install docx   (anywhere on NODE_PATH)
//   node reports/sustainability/build_report.js
// Every number in the text comes from IN below: change an input, rebuild, and the totals follow.
// [[...]] in the text = a gap for the team to fill (yellow in the document).
const fs = require('fs'), path = require('path');
const d = require('docx');

// ---------------------------------------------------------------- inputs
const IN = {
  people: 9, hours: 150,               // ASSUMPTION: 6 ECTS x 25 h, until the team gives real hours
  rate: 20,                            // ASSUMPTION: EUR/h, junior engineer
  kwh: 350,                            // g CO2e/kWh, course slides p. 84
  laptopW: 40, laptopEmb: 4,           // course slides p. 85 (W, g CO2e/h)
  boxW: 2.4, boxWmin: 2.0, boxWmax: 2.8, // design estimate, hw/DESIGN_NOTES.md (never measured)
  boxHours: 50,                        // ASSUMPTION: hours each box ran, bench + field + competition
  cellWh: 12.6, usable: 0.9,           // 3.6 V x 3.5 Ah
  chg: 0.85 * 3.7 / 5,                 // wall adapter x linear charger
  pi: 6.5, modules: 2.6, cell: 65 / 1000, box365: 0.19 * 2, // kg CO2e: [1], [2], per Wh [3], kg PP x 2 kg/kg
  airKg: 0.4, airKm: [9400, 8900], air: 0.936, // Las Vegas, Chengdu -> Barcelona; kg CO2e/t-km [4]
  elm: 22,                             // kg CO2e per year, course slides p. 88
  spentInclVat: { Pi: 91.30, SD: 22.28, LDO: 16.49, gauge: 33.22, Diotronic: 60.55 + 10.82 + 8.23 + 17.12,
    Ebyte: 28.43 / 1.12, Pololu: 91.33 / 1.10, nRF: 10.99, CP2102: 9.99, IKEA: 6.99 },
  shipping: 8.99 / 1.12 + 26.45 / 1.10,
  bomPurchased: 302.64, bomEst: 148.29, bom: 146.02, bomVat: 166.62,
};
const f = (x, n = 1) => x.toFixed(n), th = x => Math.round(x).toLocaleString('en-US');
const H = IN.people * IN.hours;
const lapG = IN.laptopEmb + IN.laptopW * IN.kwh / 1000;
const laptops = H * lapG / 1000;
const wallW = IN.boxW / IN.chg, boxG = wallW * IN.kwh / 1000;
const use = 2 * IN.boxHours * boxG / 1000;
const chargeG = IN.cellWh / IN.chg * IN.kwh / 1000;
const cell = IN.cell * IN.cellWh;
const oneBox = IN.pi + IN.modules + cell + IN.box365, boxes = 2 * oneBox;
const air = IN.airKg / 1000 * (IN.airKm[0] + IN.airKm[1]) * IN.air;
const total = laptops + boxes + air + use;
const spent = Object.values(IN.spentInclVat).reduce((a, b) => a + b, 0);
const spares = spent - IN.bomPurchased - IN.shipping;
const labour = H * IN.rate;
// [label, estimate 24-Oct (hw/BOM_revC.csv), final BoM 13-Dec], EUR per box without VAT
const cost = [
  ['Raspberry Pi 3 Model A+', 22.75, 37.73],
  ['5 V converter and ideal diode (Pololu)', 22.78 + 5.70, 23.59 + 5.90],
  ['Battery fuel gauge', 5.69, 13.73],
  ['microSD card', 6.00, 9.21],
  ['Battery cell and holder', 8.22 + 2.94, 9.85 + 1.29],
  ['Radio module and antenna', 3.60, 3.46],
  ['Lab-milled carrier board', 15, 15],
  ['Radio adapter board (in the final BoM, counted with the carrier)', 16, 0],
];
const sum = i => cost.reduce((a, r) => a + r[i], 0);
cost.push(['Connectors, switches, small parts, box, fixings', IN.bomEst - sum(1), IN.bom - sum(2)]);
const small = cost[cost.length - 1];
console.log({ H, lapG, laptops, wallW, boxG, use, chargeG, cell, oneBox, boxes, air, total, elms: total / IN.elm,
  runtime: [IN.boxWmax, IN.boxW, IN.boxWmin].map(w => IN.cellWh * IN.usable / w), spent, spares, labour, small });

// ---------------------------------------------------------------- helpers
const FONT = 'Calibri', INK = '1F2933', GREEN = '1E5F4B';
function runs(t, o = {}) {
  return t.split(/(\[\[.*?\]\]|\*\*.*?\*\*)/).filter(Boolean).map(s =>
    s.startsWith('[[') ? new d.TextRun({ ...o, text: '[' + s.slice(2, -2) + ']', highlight: 'yellow' })
    : s.startsWith('**') ? new d.TextRun({ ...o, text: s.slice(2, -2), bold: true })
    : new d.TextRun({ ...o, text: s }));
}
const P = (t, o = {}) => new d.Paragraph({ spacing: { after: 120 }, ...o, children: runs(t) });
const H1 = t => new d.Paragraph({ heading: d.HeadingLevel.HEADING_1, children: [new d.TextRun(t)] });
const H2 = t => new d.Paragraph({ heading: d.HeadingLevel.HEADING_2, children: [new d.TextRun(t)] });
const B = t => new d.Paragraph({ numbering: { reference: 'b', level: 0 }, spacing: { after: 60 }, children: runs(t) });
const CAP = t => new d.Paragraph({ spacing: { before: 120, after: 80 }, keepNext: true, children: runs(t, { bold: true, size: 20 }) });
const line = { style: d.BorderStyle.SINGLE, size: 4, color: 'C5CED6' };
const none = { style: d.BorderStyle.NONE, size: 0, color: 'FFFFFF' };
function T(widths, rows, { right = [], last = false } = {}) {
  return new d.Table({
    width: { size: widths.reduce((a, b) => a + b), type: d.WidthType.DXA }, columnWidths: widths,
    rows: rows.map((r, i) => new d.TableRow({ tableHeader: i === 0, cantSplit: true, children: r.map((c, j) => new d.TableCell({
      width: { size: widths[j], type: d.WidthType.DXA },
      margins: { top: 50, bottom: 50, left: 90, right: 90 },
      borders: { top: i ? line : none, bottom: line, left: none, right: none },
      shading: i === 0 ? { type: d.ShadingType.CLEAR, fill: 'E6EFEB', color: 'auto' } : undefined,
      children: [new d.Paragraph({ alignment: right.includes(j) ? d.AlignmentType.RIGHT : d.AlignmentType.LEFT,
        children: runs(c, { size: 20, bold: i === 0 || (last && i === rows.length - 1) || undefined }) })],
    })) })),
  });
}
const GAP = () => new d.Paragraph({ spacing: { after: 60 }, children: [] });
const W = 9638; // A4 minus 2 cm margins

// ---------------------------------------------------------------- content
const kids = [
  new d.Paragraph({ heading: d.HeadingLevel.TITLE, children: [new d.TextRun('Sustainability Report')] }),
  P('MTP F26, Team C. December 2026.'),
  P('[[DRAFT 16-Dec-26. Yellow text marks what the team still has to complete or confirm. Delete this line at the end.]]'),
  P(`This chapter covers the work done in the course: planning, design, building two boxes, and the competition. There is no business phase to assess. Our estimate is about **${th(total)} kg CO2e** for the whole project. Nearly half comes from our laptops and most of the rest from making the electronics. Running the two boxes adds less than 1%.`),

  H1('Environmental'),
  H2('Impact of the device'),
  P(`One box takes about ${IN.boxW} W from its battery (${f(IN.boxWmin)}–${f(IN.boxWmax)} W depending on the load). This is a design estimate: we did not measure the finished box. [[Carlos / Michele: confirm, or give the measured current.]] At that power the 3.5 Ah cell lasts about ${f(IN.cellWh * IN.usable / IN.boxW)} hours.`),
  P(`With the course factor of ${IN.kwh} g CO2e per kWh and typical charger losses, an hour of use causes about ${f(boxG)} g CO2e and a full battery charge about ${f(chargeG, 0)} g. Making one box causes about ${f(oneBox, 0)} kg, as much as about ${th(100 * Math.round(oneBox * 1000 / boxG / 100))} hours of use. The way to a greener box is therefore to use less electronics and keep it in use for longer, more than to save power.`),

  H2('Impact of the whole project'),
  CAP('Table 1. Estimated footprint of the project'),
  T([2900, 5238, 1500], [
    ['Source', 'How we calculated it', 'kg CO2e'],
    ['Our laptops', `${IN.people} people × ${IN.hours} h × ${lapG} g/h, with the course method (${IN.laptopW} W plus the laptop’s own manufacture). [[${IN.hours} h per person is the 6 ECTS workload. Replace with real hours.]]`, f(laptops)],
    ['Making the two boxes', `Per box: Raspberry Pi ${IN.pi} [1], other modules about ${IN.modules} [2], battery ${f(cell)} [3], container ${f(IN.box365)}`, f(boxes)],
    ['Air freight of parts', `Two parcels, from China and the USA, taken as ${IN.airKg} kg each, at ${IN.air} kg CO2e per tonne-km [4]`, f(air)],
    ['Running the boxes', `Two boxes, about ${IN.boxHours} h each. [[Confirm the hours.]]`, f(use)],
    ['Travel to campus and tests', '[[Give a typical trip per person: km, transport and number of days. A car emits about 250 g CO2e per km (course slides).]]', '[[to add]]'],
    ['Total without travel', '', f(total)],
  ], { right: [2], last: true }),
  GAP(),
  P(`An elm absorbs about ${IN.elm} kg of CO2 per year, so ${f(total / IN.elm)} elms would need a year to compensate for the project. These figures are estimates, good for comparing sources but not exact. The laptop hours and parcel weights are assumptions. For the other modules we used the highest value published for a small microcontroller board. The total leaves out spare parts, road deliveries, laboratory equipment and the AI assistants we used for programming and design. [[Team: confirm the AI statement.]]`),
  P(`Two parcels with less than 50 g of parts that ended in the boxes caused about ${f(air, 0)} kg CO2e, about as much as making one of our Raspberry Pi boards. Ordering once, from European stock, would avoid most of this.`),

  H2('Suppliers, hazardous materials and minerals'),
  CAP('Table 2. What our main suppliers publish'),
  T([2050, 2650, 2350, 2588], [
    ['Supplier', 'Sustainability and emissions', 'RoHS', 'Minerals and working conditions'],
    ['Raspberry Pi (computer)', 'Yes. Measures Scope 1, 2 and 3 emissions and the life cycle of its products [5]', 'Declared for the 3 Model A+ [6]', 'No statement found on the pages we checked'],
    ['Nordic Semiconductor (radio chip)', 'Yes. Publishes ESG and annual reports [7]', 'Not checked separately', 'Member of the RBA and the Responsible Minerals Initiative. Requires its suppliers to follow the RBA Code [7]'],
    ['Ebyte (radio module)', 'No report found', 'Claimed in the module manual. No certificate seen', 'No information found'],
    ['Pololu (power boards)', 'No report found', 'Both boards marked RoHS 3 compliant [8]', 'No information found'],
    ['IKEA (container)', 'Yes. Publishes sustainability and climate reports [9]', 'Not applicable (polypropylene)', 'Not checked'],
    ['Diotronic (small parts)', 'No report found', 'No declaration requested', 'Generic parts, maker unknown'],
  ]),
  GAP(),
  P('**Dangerous chemicals.** The computer and the power boards are declared RoHS compliant, which limits lead, mercury, cadmium, hexavalent chromium and two groups of brominated flame retardants. We have no such declaration for the generic parts. The solder we used was [[lead-free / leaded: Carlos to confirm]]. The lithium-ion cell is hazardous waste if it is damaged or thrown in a normal bin.'),
  P('**Conflict minerals and working conditions.** We cannot assure that the raw materials are conflict-free, or that every factory is low-risk under the RBA questionnaire (formerly EICC SAQ). Only Nordic gives clear commitments, and even there conflict-free supply is stated as a goal. With small quantities from online and local shops, we could not trace the rest. In a commercial project we would choose suppliers that provide a minerals report and a RoHS declaration before comparing prices.'),

  H2('Recycling, repair and waste'),
  B('**Reuse.** The computer, radio, 5 V converter, ideal diode, fuel gauge and charger are separate modules. The computer, the radio adapter, the battery and the panel leads come out without desoldering. The container is a normal food box.'),
  B('**Repair and upgrade.** The carrier board has through-hole parts on one copper layer, so it can be repaired with a basic soldering iron. The software is updated through the SD card. Raspberry Pi will make this board until at least January 2030 [6].'),
  B('**Weak point.** Nordic marks the nRF24 radio family as not recommended for new designs [10]. Because the radio sits on its own small adapter board, it could be replaced without a new carrier.'),
  B('**Cradle to cradle.** The design does not meet it. It was made to be repaired and taken apart, but not from recycled material, and the boards and cells cannot return to their makers through us.'),
  B('**Waste.** One carrier board had mistakes and was milled again, a board made for Quick Mode was not used, the 3D-printed support needed several versions, and one microSD card failed after the drop test. We did not set up a waste plan at the start. [[What happened to these parts? Suggested: boards, card and cells to an electronic-waste and battery collection point, and unused parts to the laboratory.]]'),

  H2('Environmental risks'),
  P('The impact would have been higher if the drop test had destroyed a computer or a cell, as each replacement adds its manufacture and a new delivery. It would also grow if a late part forced another express order, or if the old boxes ended in general waste.'),

  H1('Economic'),
  H2('Cost of the project'),
  P(`One box costs **€${f(IN.bom, 2)} without VAT** (€${f(IN.bomVat, 2)} with VAT) in the final bill of materials. The project needed more than the two boxes, so Table 3 shows what a customer would be charged.`),
  CAP('Table 3. Cost of the whole project'),
  T([2900, 5238, 1500], [
    ['Item', 'Basis', 'EUR'],
    ['Our time', `${th(H)} h × €${IN.rate}/h. [[Both values are assumptions: use real hours and agree on a rate.]]`, th(labour)],
    ['Parts in the two boxes', 'Purchased items in the final bill of materials, with VAT', th(IN.bomPurchased)],
    ['Spare parts and test equipment', 'Other items on the invoices, with VAT. [[Check that no invoice is missing.]]', th(spares)],
    ['Shipping', 'Ebyte and Pololu orders', th(IN.shipping)],
    ['Two lab-milled boards', 'Rate set by the course rules', '30'],
    ['Total', '', th(labour + spent + 30)],
  ], { right: [2], last: true }),
  GAP(),
  P(`Time is about ${f(100 * labour / (labour + spent + 30), 0)}% of the cost. Saving some hours of work would matter more than any cheaper component.`),

  H2('Estimated and final cost'),
  P(`We estimated €${f(IN.bomEst, 2)} per box on 24 October and finished at €${f(IN.bom, 2)}, ${f(100 * (IN.bomEst - IN.bom) / IN.bomEst)}% lower. The total hides larger differences that cancelled out.`),
  CAP('Table 4. Cost per box without VAT (EUR)'),
  T([5438, 1400, 1400, 1400], [
    ['Item', 'Estimate', 'Final', 'Change'],
    ...cost.map(r => [r[0], f(r[1], 2), f(r[2], 2), Math.abs(r[2] - r[1]) < 0.005 ? '0.00' : (r[2] > r[1] ? '+' : '−') + f(Math.abs(r[2] - r[1]), 2)]),
    ['Total', f(IN.bomEst, 2), f(IN.bom, 2), '−' + f(IN.bomEst - IN.bom, 2)],
  ], { right: [1, 2, 3], last: true }),
  GAP(),
  B(`**The computer and fuel gauge cost €${f(37.73 - 22.75 + 13.73 - 5.69, 2)} more per box.** The estimate used normal shop prices, but that shop had no stock of the Raspberry Pi, and we bought both parts from online resellers at higher prices. Lesson: estimate with the price we can really buy at.`),
  B(`**Small parts cost €${f(small[1] - small[2], 2)} less per box.** We bought most of them in a local shop in Barcelona and not in the online orders we had planned. This also avoided several shipments.`),
  B('**The radio adapter board is counted with the carrier** as one lab-milled board in the final bill of materials.'),

  H2('Decisions that reduced the cost, and what we would change'),
  P('We reduced the cost with one radio and one antenna for all modes, a one-layer board milled at the university, a standard food container and a 3D-printed support made at UPC.'),
  P('We could repeat the project with fewer resources:'),
  B('**A smaller computer.** Our first design used a Raspberry Pi Pico 2, at an estimated €40–55 per box. Changing to the Raspberry Pi 3 raised that estimate to €70–90, but let us use Linux and Python. A published study gives about 0.5 kg CO2e for making the original Pico [2], against 6.5 kg for our computer. It would also need far less power.'),
  B('**Fewer spare parts.** We bought 20 voltage regulators to use two, and four Ebyte radio modules to use two. We also bought two generic radio modules because the first order was late.'),
  B('**Fewer designs.** We designed three carrier boards and built the third. Asking the laboratory for its limits first would have saved one full design.'),

  H2('Economic risks'),
  P('If the project were repeated, the cost could change with component prices and stock, as the Raspberry Pi showed. Other risks are import charges on orders from outside the EU, a second board or module after a mistake or a failed drop test, and above all extra hours.'),

  H1('Social'),
  H2('Influence on the team'),
  P('The project asked each of us to work with people from other specialities, to defend technical choices and to depend on other people’s deadlines. [[Each member: one or two honest sentences on what changed in how you work or think, for example about teamwork, responsibility, buying parts, or the impact of electronics.]]'),
  T([2200, 7438], [['Member', 'What I take from the project'],
    ...['Adrián', 'Bikash', 'Carlos', 'Guillem', 'Ibrahim', 'Marcos', 'Michele', 'Santiago', 'Sofia'].map(n => [n, '[[to write]]'])]),
  GAP(),
  P('On professional standards, this report marks its estimates as estimates and states where we could not trace a supplier.'),

  H2('Impact on other people'),
  B('**Other teams.** We wrote the Network Mode protocol after a joint meeting and shared it, so that different devices could work as one network. In a test before the competition, a node from another team received and relayed our file.'),
  B('**Future students.** Our hardware files, code and test results are in public repositories, so others can reuse them.'),
  B('**People around us.** We transmitted in a free band that is shared with WiFi and Bluetooth, so our tests could disturb others. We used the lowest power setting of the radio in every mode except the mid-range one.'),
  B('**People in the supply chain.** Mining and assembling electronics affects workers we never meet. As explained above, we could not check their conditions for most of our parts.'),

  H2('Social risks'),
  P('The impact could become negative if a damaged lithium cell caused a fire, if a higher radio power disturbed other users, or if the workload fell on a few people. We reduced the first risk with a fuse, protection against a reversed cell and a mechanical support for the drop test. [[Team: was the work shared fairly? Add one sentence.]]'),

  H1('Sources'),
  ...[
    'Raspberry Pi, Carbon Removal Credit: 6.5 kg of CO2 to offset the manufacture, shipping and disposal of one board. raspberrypi.com/products/carbon-removal-credit',
    'X. Chen et al., “From Component to System: Rethinking Edge Computing Design Through a Carbon-Aware Lens”, ACM SIGENERGY Energy Informatics Review 5(2), 2025: 0.52 to 2.59 kg CO2e per board, up to the factory gate. doi.org/10.1145/3757892.3757910',
    'C. Xu et al., “Future greenhouse gas emissions of automotive lithium-ion battery cell production”, Resources, Conservation and Recycling, 2022: 41 to 89 kg CO2e per kWh. We used 65. doi.org/10.1016/j.resconrec.2022.106606',
    'GLEC Framework v3.2, long-haul air freight in passenger aircraft, as listed by greencalculus.com.',
    'Raspberry Pi, Sustainability pages and news. raspberrypi.com/sustainability',
    'Raspberry Pi 3 Model A+ product page. raspberrypi.com/products/raspberry-pi-3-model-a-plus',
    'Nordic Semiconductor, Corporate Social Responsibility and Conflict Minerals pages. nordicsemi.com',
    'Pololu, product pages 2891 and 5388. pololu.com',
    'IKEA, Sustainability reporting. ikea.com/global/en/our-business/reports/sustainability-reporting',
    'Nordic Semiconductor, nRF24 Series. nordicsemi.com/Products/nRF24-series',
  ].map(t => new d.Paragraph({ numbering: { reference: 'src', level: 0 }, spacing: { after: 40 }, children: runs(t, { size: 18 }) })),
  P('Course material: E. Vidal, “Environmental, Social and Economic Impact Assessment” (laptop method, electricity, car and elm factors). MTP F26 competition rules, Annex I. Costs: Team C final bill of materials (13-Dec-26) and invoices.', { spacing: { before: 80 } }),
];

const hs = (size, before, after) => ({ run: { font: FONT, size, bold: true, color: GREEN }, paragraph: { spacing: { before, after }, keepNext: true } });
const doc = new d.Document({
  creator: 'MTP F26 Team C', title: 'Sustainability Report',
  styles: { default: { document: { run: { font: FONT, size: 22, color: INK }, paragraph: { spacing: { line: 264 } } },
    title: hs(44, 0, 80), heading1: hs(30, 320, 100), heading2: hs(24, 200, 80) } },
  numbering: { config: [
    { reference: 'b', levels: [{ level: 0, format: d.LevelFormat.BULLET, text: '•', alignment: d.AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 260 } } } }] },
    { reference: 'src', levels: [{ level: 0, format: d.LevelFormat.DECIMAL, text: '[%1]', alignment: d.AlignmentType.LEFT, style: { paragraph: { indent: { left: 500, hanging: 500 } } } }] } ] },
  sections: [{ properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: { default: new d.Footer({ children: [new d.Paragraph({ alignment: d.AlignmentType.RIGHT, children: [
      new d.TextRun({ text: 'MTP F26 Team C   ', size: 18 }), new d.TextRun({ children: [d.PageNumber.CURRENT], size: 18 })] })] }) },
    children: kids }],
});
const out = path.join(__dirname, 'TeamC_Sustainability_Report_DRAFT.docx');
d.Packer.toBuffer(doc).then(b => { fs.writeFileSync(out, b); console.log(out); });
