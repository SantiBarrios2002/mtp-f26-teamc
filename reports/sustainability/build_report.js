// Builds the Team C Sustainability Report (Annex I of the MTP F26 rules) as a Word file.
//   npm install docx   (anywhere on NODE_PATH)
//   node reports/sustainability/build_report.js
// Every number in the text comes from IN below: change an input, rebuild, and the totals follow.
// [[...]] in the text = a gap for the team to fill (yellow in the document).
const fs = require('fs'), path = require('path');
const d = require('docx');

// ---------------------------------------------------------------- inputs
const IN = {
  // Whole numbers on purpose (Santiago, 17-Dec): everything here is an assumption or an approximation.
  people: 9, hours: 150,               // ASSUMPTION: 6 ECTS x 25 h, until the team gives real hours
  rate: 20,                            // ASSUMPTION: EUR/h, junior engineer
  kwh: 350,                            // g CO2e/kWh, course slides p. 84
  laptop: 18,                          // g CO2e/h: 40 W x 350 g/kWh + 4 g/h manufacture, course slides p. 85
  wallW: 4,                            // W from the socket: 2-3 W design estimate (hw/DESIGN_NOTES.md) + charger losses
  boxHours: 50,                        // ASSUMPTION: hours each box ran, bench + field + competition
  pi: 7, modules: 3, cellBox: 1,       // kg CO2e per box: 6.5 [1]; 2.59 [2]; battery 0.8 [3] + container 0.4
  parcels: 2, parcelG: 400, km: 9000, air: 1, // ASSUMPTION weights; kg CO2e per tonne-km, 0.936 [4]
  spentInclVat: { Pi: 91.30, SD: 22.28, LDO: 16.49, gauge: 33.22, Diotronic: 60.55 + 10.82 + 8.23 + 17.12,
    Ebyte: 28.43 / 1.12, Pololu: 91.33 / 1.10, nRF: 10.99, CP2102: 9.99, IKEA: 6.99 },
  shipping: 8.99 / 1.12 + 26.45 / 1.10,
  bomPurchased: 302.64, bomEst: 148.29, bom: 146.02, bomVat: 166.62,
};
const f = (x, n = 0) => x.toFixed(n), th = x => Math.round(x).toLocaleString('en-US');
const H = IN.people * IN.hours;
const laptops = H * IN.laptop / 1000;
const boxG = IN.wallW * IN.kwh / 1000;
const use = 2 * IN.boxHours * boxG / 1000;
const oneBox = IN.pi + IN.modules + IN.cellBox, boxes = 2 * oneBox;
const air = IN.parcels * IN.parcelG / 1e6 * IN.km * IN.air;
const total = laptops + boxes + air + use, about = 10 * Math.round(total / 10);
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
console.log({ H, laptops, boxG, use, oneBox, boxes, air, total, about, spent, spares, labour, small });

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
  P(`This chapter covers the work done in the course: planning, design, building two boxes, and the competition. There is no business phase to assess. We estimate about **${about} kg CO2e** for the whole project. Nearly half comes from our laptops and most of the rest from making the electronics. Running the two boxes adds less than 1%.`),
  P('**All the CO2e figures are rough approximations based on assumptions, so we give them in whole numbers.** Table 5 lists every value we used and where it comes from.'),

  H1('Environmental'),
  H2('Impact of the device'),
  P('One box takes between 2 and 3 W from its battery. This is an estimate from the design, because we did not measure the finished box. At that power the battery lasts about 5 hours.'),
  P(`An hour of use causes about ${f(boxG)} g CO2e and a full battery charge about 7 g. Making one box causes about ${oneBox} kg, as much as thousands of hours of use. The way to a greener box is therefore to use less electronics and keep it in use for longer, more than to save power.`),

  H2('Impact of the whole project'),
  CAP('Table 1. Approximate footprint of the project'),
  T([2900, 5238, 1500], [
    ['Source', 'How we calculated it', 'kg CO2e'],
    ['Our laptops', `${IN.people} people × ${IN.hours} h × ${IN.laptop} g/h. The hours are the official workload for 6 ECTS`, f(laptops)],
    ['Making the two boxes', `2 boxes × ${oneBox} kg: Raspberry Pi ${IN.pi}, other modules ${IN.modules}, battery and container ${IN.cellBox}`, f(boxes)],
    ['Air freight of parts', `${IN.parcels} parcels (from China and the USA) × ${IN.parcelG} g × ${th(IN.km)} km × ${IN.air} kg per tonne-km`, f(air)],
    ['Running the boxes', `2 boxes × ${IN.boxHours} h × ${IN.wallW} W from the socket`, 'under 1'],
    ['Travel to campus and tests', 'We did not record our trips. For scale, every 100 km by car would add about 25 kg (250 g per km, course slides)', 'not included'],
    ['Total without travel', '', `about ${about}`],
  ], { right: [2], last: true }),
  GAP(),
  P('An elm absorbs about 22 kg of CO2 per year (course slides), so two or three elms would need a year to compensate for the project. The figures are good for comparing sources, not as exact values. The total leaves out travel, spare parts, road deliveries and the university facilities: classrooms, the electronics laboratory, its milling machine and the 3D printer. We used them for a small share of their life and had no data on their energy use. It also leaves out the AI assistants that we used for coding and tools (Claude and Codex), because we had no way to measure their energy use.'),
  P(`Two parcels with less than 50 g of parts that ended in the boxes caused about ${f(air)} kg CO2e, as much as making one of our Raspberry Pi boards. Ordering once, from European stock, would avoid most of this.`),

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
  P('**Dangerous chemicals.** The computer and the power boards are declared RoHS compliant, which limits lead, mercury, cadmium, hexavalent chromium and two groups of brominated flame retardants. We have no such declaration for the generic parts. We also did not check whether the solder was lead-free, which we should have done before using it. The lithium-ion cell is hazardous waste if it is damaged or thrown in a normal bin.'),
  P('**Conflict minerals and working conditions.** We cannot assure that the raw materials are conflict-free, or that every factory is low-risk under the RBA questionnaire (formerly EICC SAQ). Only Nordic gives clear commitments, and even there conflict-free supply is stated as a goal. With small quantities from online and local shops, we could not trace the rest. In a commercial project we would choose suppliers that provide a minerals report and a RoHS declaration before comparing prices.'),

  H2('Recycling, repair and waste'),
  B('**Reuse.** The computer, radio, 5 V converter, ideal diode, fuel gauge and charger are separate modules. The computer, the radio adapter, the battery and the panel leads come out without desoldering. The container is a normal food box.'),
  B('**Repair and upgrade.** The carrier board has through-hole parts on one copper layer, so it can be repaired with a basic soldering iron. The software is updated through the SD card. Raspberry Pi will make this board until at least January 2030 [6].'),
  B('**Weak point.** Nordic marks the nRF24 radio family as not recommended for new designs [10]. Because the radio sits on its own small adapter board, it could be replaced without a new carrier.'),
  B('**Fragile antenna mounting.** We stuck the flex antennas to the inside wall of the box with their adhesive, and one broke when it was peeled off too quickly. A clip or a small holder would let the antenna come out for a repair without damage.'),
  B('**Cradle to cradle.** The design does not meet it. It was made to be repaired and taken apart, but not from recycled material, and the boards and cells cannot return to their makers through us. It could be built again with reused parts: the computer, radio and power modules plug in, so only a new carrier board and new small parts would be needed.'),
  B('**Waste.** One carrier board had mistakes and was milled again, a board made for Quick Mode was not used, the 3D-printed support needed several versions, one microSD card failed after the drop test, and one flex antenna broke when it was peeled off the box wall too quickly. We did not set up a waste plan at the start.'),
  B('**After the competition.** One box stays with the professors. We will reuse the Raspberry Pi of the other box, and its components can be desoldered for other projects. The failed microSD card cannot be used again and has to go to an electronic-waste collection point.'),

  H2('Environmental risks'),
  P('Fragile parts such as the flex antennas and the microSD card were the ones that failed. The impact would have been higher if the drop test had destroyed a computer or a cell, as each replacement adds its manufacture and a new delivery. It would also grow if a late part forced another express order, or if the old boxes ended in general waste.'),

  H1('Economic'),
  H2('Cost of the project'),
  P(`One box costs **€${f(IN.bom, 2)} without VAT** (€${f(IN.bomVat, 2)} with VAT) in the final bill of materials. The project needed more than the two boxes, so Table 3 shows what a customer would be charged.`),
  CAP('Table 3. Cost of the whole project'),
  T([2900, 5238, 1500], [
    ['Item', 'Basis', 'EUR'],
    ['Our time', `${th(H)} h × €${IN.rate}/h, what a customer might pay for a junior engineer. Both values are assumptions`, th(labour)],
    ['Parts in the two boxes', 'Purchased items in the final bill of materials, with VAT', th(IN.bomPurchased)],
    ['Spare parts and test equipment', 'Other items on the invoices, with VAT', th(spares)],
    ['Shipping', 'Ebyte and Pololu orders', th(IN.shipping)],
    ['Two lab-milled boards', 'Rate set by the course rules', '30'],
    ['Total', '', 'about ' + th(1000 * Math.round((labour + spent + 30) / 1000))],
  ], { right: [2], last: true }),
  GAP(),
  P(`Time is about ${f(100 * labour / (labour + spent + 30), 0)}% of the cost. Saving some hours of work would matter more than any cheaper component.`),

  H2('Estimated and final cost'),
  P(`We estimated €${f(IN.bomEst)} per box on 24 October and finished at €${f(IN.bom)}. The total hides larger differences that cancelled out.`),
  CAP('Table 4. Cost per box without VAT, in whole euros (rows may not add up exactly)'),
  T([5438, 1400, 1400, 1400], [
    ['Item', 'Estimate', 'Final', 'Change'],
    ...cost.map(r => [r[0], f(r[1]), f(r[2]), Math.abs(r[2] - r[1]) < 0.5 ? '0' : (r[2] > r[1] ? '+' : '−') + f(Math.abs(r[2] - r[1]))]),
    ['Total', f(IN.bomEst), f(IN.bom), '−' + f(IN.bomEst - IN.bom)],
  ], { right: [1, 2, 3], last: true }),
  GAP(),
  B(`**The computer and fuel gauge cost about €${f(37.73 - 22.75 + 13.73 - 5.69)} more per box.** The estimate used normal shop prices, but that shop had no stock of the Raspberry Pi, and we bought both parts from online resellers at higher prices. Lesson: estimate with the price we can really buy at.`),
  B(`**Small parts cost about €${f(small[1] - small[2])} less per box.** We bought most of them in a local shop in Barcelona and not in the online orders we had planned. This also avoided several shipments.`),
  B('**The radio adapter board is counted with the carrier** as one lab-milled board in the final bill of materials.'),

  H2('Decisions that reduced the cost, and what we would change'),
  P('We reduced the cost with one radio and one antenna for all modes, a one-layer board milled at the university, a standard food container and a 3D-printed support made at UPC.'),
  P('We could repeat the project with fewer resources:'),
  B('**A smaller computer.** Our first design used a Raspberry Pi Pico 2, at an estimated €40–55 per box. Changing to the Raspberry Pi 3 raised that estimate to €70–90, but let us use Linux and Python. Making the original Pico emits less than 1 kg CO2e according to a study [2], against about 7 kg for our computer [1]. The two figures come from different sources, so the comparison is approximate. It would also need far less power.'),
  B('**Fewer spare parts.** We bought 20 voltage regulators to use two, and four Ebyte radio modules to use two. We also bought two generic radio modules because the first order was late.'),
  B('**Fewer designs.** We designed three carrier boards and built the third. Asking the laboratory for its limits first would have saved one full design.'),

  H2('Economic risks'),
  P('If the project were repeated, the cost could change with component prices and stock, as the Raspberry Pi showed. Other risks are import charges on orders from outside the EU, a second board or module after a mistake or a failed drop test, and above all extra hours.'),

  H1('Social'),
  H2('Influence on the team'),
  P('The project asked each of us to work with people from other specialities, to defend technical choices and to depend on other people’s deadlines.'),
  P('Our main lesson is that management tools, such as the project plan and the action item list, are a great help, but competence and skills matter more.'),
  P('On professional standards, this report marks its estimates as estimates and states where we could not trace a supplier.'),

  H2('Impact on other people'),
  B('**Other teams.** We wrote the Network Mode protocol after a joint meeting and shared it, so that different devices could work as one network. In a test before the competition, a node from another team received and relayed our file.'),
  B('**Future students.** Our hardware files, code and test results are in public repositories, so others can reuse them.'),
  B('**People around us.** We transmitted in a free band that is shared with WiFi and Bluetooth, so our tests could disturb others. We used the lowest power setting of the radio in every mode except the mid-range one.'),
  B('**People in the supply chain.** Mining and assembling electronics affects workers we never meet. As explained above, we could not check their conditions for most of our parts.'),

  H2('Social risks'),
  P('The impact could become negative if a damaged lithium cell caused a fire, if a higher radio power disturbed other users, or if the workload fell on a few people. We reduced the first risk with a fuse, protection against a reversed cell and a mechanical support for the drop test.'),

  H1('Values and sources'),
  P('“Published” means that we took the value from the source and rounded it. “Assumption” means that we chose it ourselves.'),
  CAP('Table 5. Values used in the calculations'),
  T([2700, 3100, 3838], [
    ['Input', 'Value used', 'Where it comes from'],
    ['Electricity', `${IN.kwh} g CO2e per kWh`, 'Published: course slides, p. 84'],
    ['Laptop', `${IN.laptop} g CO2e per hour`, 'Published: course slides, p. 85 (40 W of electricity, plus 4 g per hour for making the laptop)'],
    ['Hours of work', `${IN.people} people × ${IN.hours} h`, 'Assumption: 6 ECTS × 25 h'],
    ['Making a Raspberry Pi', `${IN.pi} kg CO2e`, 'Published by the maker for one of its boards, not for our exact model [1]'],
    ['Making the other modules', `${IN.modules} kg CO2e per box`, 'Assumption: the highest value in a study of small boards [2]'],
    ['Making the battery', 'under 1 kg CO2e', 'Published range per kWh [3], for a battery of about 13 Wh'],
    ['Making the container', 'under 1 kg CO2e', 'Assumption: 200 g of polypropylene at 2 kg CO2e per kg'],
    ['Air freight', `${IN.air} kg CO2e per tonne-km`, 'Published [4]. Parcel weight and distance are assumptions'],
    ['Power of one box', `2–3 W from the battery, ${IN.wallW} W from the socket`, 'Our design estimate. Charger losses are an assumption'],
    ['Hours of use', `${IN.boxHours} h per box`, 'Assumption'],
    ['Cost of our time', `€${IN.rate} per hour`, 'Assumption'],
    ['Cost of parts', 'Tables 3 and 4', 'Final bill of materials and invoices. The estimate is our parts list of 24 October'],
  ]),
  H2('Sources'),
  ...[
    'Raspberry Pi, Carbon Removal Credit: 6.5 kg of CO2 to offset the manufacture, shipping and disposal of one board. raspberrypi.com/products/carbon-removal-credit',
    'X. Chen et al., “From Component to System: Rethinking Edge Computing Design Through a Carbon-Aware Lens”, ACM SIGENERGY Energy Informatics Review 5(2), 2025: 0.52 to 2.59 kg CO2e per board, up to the factory gate. doi.org/10.1145/3757892.3757910',
    'C. Xu et al., “Future greenhouse gas emissions of automotive lithium-ion battery cell production”, Resources, Conservation and Recycling, 2022: 41 to 89 kg CO2e per kWh. We used the middle of the range. doi.org/10.1016/j.resconrec.2022.106606',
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
const out = path.join(__dirname, 'TeamC_Sustainability_Report.docx');
d.Packer.toBuffer(doc).then(b => { fs.writeFileSync(out, b); console.log(out); });
