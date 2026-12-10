const fs = require("fs");
const d = require("docx");
const { Document, Packer, Paragraph, TextRun, Table, TableRow, TableCell, WidthType, ShadingType,
  HeadingLevel, AlignmentType, LevelFormat, BorderStyle, Footer, PageNumber } = d;

const NAVY = "00334A", RED = "CF0429", ORANGE = "FF6300", TINT = "E8F0F4";
const W = 9638; // A4 content width at 2 cm margins (DXA)

const p = (text, opts = {}) => new Paragraph({ spacing: { after: 120 }, ...opts,
  children: (Array.isArray(text) ? text : [text]).map(t => typeof t === "string" ? new TextRun(t) : t) });
const b = t => new TextRun({ text: t, bold: true });
const h1 = t => new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun(t)] });
const h2 = t => new Paragraph({ heading: HeadingLevel.HEADING_2, children: [new TextRun(t)] });
const bullet = (text) => new Paragraph({ numbering: { reference: "bul", level: 0 }, spacing: { after: 60 },
  children: (Array.isArray(text) ? text : [text]).map(t => typeof t === "string" ? new TextRun(t) : t) });

function table(headers, rows, widths) {
  const total = widths.reduce((a, c) => a + c, 0);
  const mk = (cells, head) => new TableRow({ tableHeader: head, cantSplit: true,
    children: cells.map((t, i) => { return new TableCell({
      width: { size: widths[i], type: WidthType.DXA },
      shading: head ? { type: ShadingType.CLEAR, fill: NAVY, color: "auto" } : (i === 0 ? { type: ShadingType.CLEAR, fill: TINT, color: "auto" } : undefined),
      margins: { top: 60, bottom: 60, left: 90, right: 90 },
      children: String(t).split("|").map(line => new Paragraph({ spacing: { after: 40 },
        children: [new TextRun({ text: line, bold: head, color: head ? "FFFFFF" : undefined, size: 19 })] })),
    }); }) });
  return new Table({ width: { size: total, type: WidthType.DXA }, columnWidths: widths,
    rows: [mk(headers, true), ...rows.map(r => mk(r, false))] });
}
const gap = () => new Paragraph({ spacing: { after: 60 }, children: [] });

const body = [
  new Paragraph({ spacing: { after: 60 }, children: [new TextRun({ text: "S4H SOLUTIONS LAB · S4H-LAB-NAT-HJO-001", bold: true, color: ORANGE, size: 20 })] }),
  new Paragraph({ heading: HeadingLevel.TITLE, children: [new TextRun("Health Jobs Observatory")] }),
  p([new TextRun({ text: "Lab record and build note · v0.2 DRAFT · 9 December 2026 · Prepared by the S4H PMO for Dr Bulela Vava, Managing Director", color: "4F6470" })],
    { border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: RED, space: 6 } }, spacing: { after: 240 } }),

  h1("1. Summary"),
  p("The Health Jobs Observatory is a free public website listing open public sector vacancies for every health profession in South Africa. It is rebuilt cleanly in S4H design from the architecture of the POHF Oral Health Jobs Observatory (jobs.pohf.org.za), and widens the scope from oral health to all health professions."),
  p("It runs entirely on GitHub (Actions for the daily collection, the repository for data, Pages for the website). It does not depend on Claude, this Project, the MD's Mac or any paid service. Claude was used only to write the code."),
  table(["Item", "Position at 9 December 2026"], [
    ["Category", "E – Solutions Lab initiative (internal, not a client engagement)"],
    ["Status", "Built and tested (31 automated tests pass). Not yet published: GitHub repository and website need the MD's approval (Section 9)."],
    ["Sources live at launch", "DPSA Public Service Vacancy Circular (national and nine provinces); Gauteng Professional Job Centre"],
    ["Cost to run", "R0: GitHub Actions and Pages are free for a public repository"],
    ["Code location", "12 TECHNOLOGY & DIGITAL/12 System Documentation/06 Health Jobs Observatory (code) and this Lab folder (record)"],
  ], [2600, 7038]),

  h1("2. Decisions recorded from the MD (9 December 2026, in chat)"),
  bullet([b("IP. "), "The POHF Observatory IP belongs to the MD personally. S4H may use its architecture but must rebuild cleanly with S4H design and the S4H design system. No POHF code, content or branding was copied."]),
  bullet([b("Placement. "), "Placed as a Solutions Lab solution under the proposed ID S4H-LAB-NAT-HJO-001."]),
  bullet([b("GitHub. "), "The MD is signed in to the S4H GitHub account in his browser."]),
  bullet([b("Model. "), "Free public good now; a paid layer later, after a legality check. Advert facts are free public sector information; the analysis and user analytics are S4H's own data."]),
  p([new TextRun({ text: "These are recorded as the MD's instructions in chat. They need a DEC number from the Executive Office Decision Log.", italics: true })]),

  h1("3. How it works"),
  table(["Step", "What happens", "Where"], [
    ["1. Collect (06:00 SAST daily)", "Reads this week's PSVC PDFs from gov.za and the Gauteng job table. Extracts facts per post: title, department, province, centre, posts, salary, reference, closing date, requirements summary, advert link.", "GitHub Actions: observatory/sources/"],
    ["2. Classify", "Assigns each post to one of 13 profession groups (dental, pharmacy, EMS, forensic, specialists, medical officers, nursing, rehabilitation and allied, psychology and social work, diagnostics, public health, management, support). Non-health posts outside health departments are dropped.", "observatory/taxonomy.py"],
    ["3. Store", "Merges into data/jobs.json with a stable ID (HJO-YYYY-NNNNN). Duplicates across sources are merged by province and reference. Closed adverts are kept for trend analysis.", "Git repository (full history)"],
    ["4. Publish", "Builds a static site (search, filters, insights, sources and freshness table), plus CSV, JSON and RSS. Deploys to GitHub Pages.", "site/ → GitHub Pages"],
    ["5. Watch", "If a source fails, the site shows it as 'Needs checking' and a GitHub issue is opened. Earlier listings stay until they close.", "GitHub Issues; GitHub e-mails the owner"],
  ], [2100, 5338, 2200]),
  gap(),
  p([b("Not stored or shown: "), "names, telephone numbers and e-mail addresses of contact people. The site sets no cookies, loads no third-party fonts or scripts and does no visitor tracking."]),

  h1("4. Source register"),
  table(["Source", "Status", "Notes"], [
    ["DPSA Public Service Vacancy Circular (gov.za)", "Automated", "Weekly except December. PSVC 44 (4 Dec 2026): 478 provincial and 214 national pages, 1 128 posts, of which 263 are in provincial health departments (KZN 14, Limpopo 132, Western Cape 117). This is the acceptance baseline for the first live run."],
    ["Gauteng Professional Job Centre", "Automated", "130 posts listed on 9 Dec 2026; 125 in the Department of Health. Detail pages give reference and number of posts."],
    ["National Department of Health; Free State, Limpopo, Eastern Cape, Western Cape and KZN portals", "Planned", "Many of their posts already appear in the PSVC. To be added one at a time, each with a fixture test."],
  ], [3000, 1300, 5338]),
  gap(),
  p([b("Testing limit. "), "The workspace used to build this cannot reach gov.za, so the parsers were tested against text copied from the live PSVC 44 and Gauteng pages, not against a live download. The first GitHub run is the live test (Section 8)."]),

  h1("5. Legal position: free service now, paid layer later"),
  p([new TextRun({ text: "This is a PMO assessment to support a decision, not legal advice. An IP and privacy attorney should review it before any paid product launches.", italics: true })]),
  h2("5.1 Copyright in government adverts"),
  bullet("The Copyright Act 98 of 1978 binds the state, and copyright in works made by or under the direction of the state vests in the state (sections 5 and 21(2))."),
  bullet("Section 12(8)(a) excludes copyright in official texts of a legislative, administrative or legal nature. Vacancy circulars may fall within this, but that is not certain, so the design does not rely on it."),
  bullet("Instead, the Observatory extracts facts (post, salary, date, place, reference), which copyright does not protect, and links to the official advert rather than republishing it. The only verbatim text is a requirements excerpt of up to 900 characters, with the source named."),
  bullet("Copyright reform: on 26 June 2026 the Constitutional Court upheld the fair-use framework in the Copyright Amendment Bill and sent other provisions back to Parliament. The Bill is not yet law, so today's narrower fair-dealing regime still applies."),
  h2("5.2 What S4H can charge for"),
  table(["Layer", "Recommended treatment"], [
    ["Advert facts and links", "Keep free and open. Do not sell access to the adverts themselves."],
    ["Requirements excerpts", "Free tier only. In paid products, replace with S4H's own short summaries."],
    ["S4H classification, trends, benchmarks, re-advertisement and time-open analysis, salary comparisons", "S4H's own original work. Can be sold (reports, dashboards, an API for associations, alerts)."],
    ["User analytics", "Only as aggregated or de-identified statistics unless users give informed consent (5.3)."],
  ], [3800, 5838]),
  h2("5.3 POPIA and other conditions for the paid layer"),
  bullet("Contact people's personal information is not collected (data minimisation)."),
  bullet("Before collecting any user data (accounts, alert e-mails, behaviour analytics): a privacy notice, a lawful basis and opt-in consent for electronic direct marketing (POPIA s69), a registered Information Officer, security safeguards, and an assessment of cross-border transfer (POPIA s72), because GitHub and most analytics services host data outside South Africa."),
  bullet("Online sales trigger the supplier disclosure duties in section 43 of the Electronic Communications and Transactions Act (company details, prices, terms, returns, privacy)."),
  bullet("Check the terms of use of gov.za, DPSA and the Gauteng portal before the paid launch. The gov.za terms page could not be retrieved during this check."),
  bullet("Collection is polite: one request at a time, a pause between Gauteng detail pages, and a User-Agent that names the service and how to reach it."),

  h1("6. Risks"),
  table(["Risk", "Effect", "Control"], [
    ["Source layout changes or PDFs change format", "Posts missed", "Daily health check, 'Needs checking' on the site, automatic GitHub issue, fixture tests"],
    ["gov.za blocks GitHub runner addresses", "PSVC not collected", "Second index URL; if blocked, run collection from an S4H machine or a small paid runner"],
    ["No PSVC over late December", "Few new national and provincial listings", "Expected. The Gauteng portal continues."],
    ["Withdrawn or amended posts still shown", "Wrong information", "Public 'report a problem' form; amendments parser planned"],
    ["Overlap with the POHF Observatory and the MD's role in POHF", "Conflict of interest; perceived competition", "Declare the conflict; position POHF as the oral health partner view (decision D5)"],
    ["Scheduled workflows paused for inactivity", "Site goes stale", "The daily data commit keeps the repository active; the freshness badge shows stale data"],
  ], [3000, 2300, 4338]),

  h1("7. Indicators"),
  bullet("Coverage: health posts captured against a manual count of the week's PSVC (target ≥ 95%)."),
  bullet("Accuracy: sample of 20 listings a month checked against the official advert (target ≥ 95% correct on closing date, salary and centre)."),
  bullet("Freshness: days the site was current (target ≥ 95%)."),
  bullet("Use (aggregated only, once consent and analytics are in place): visits, RSS subscribers, CSV downloads, problem reports."),

  h1("8. Pilot acceptance (first live run)"),
  bullet("The workflow completes; the site is published at the GitHub Pages address."),
  bullet("PSVC health-department posts captured are within 5% of the manual baseline for that week's circular."),
  bullet("Ten listings spot-checked against their adverts: no errors in closing date, province or link."),
  bullet("A deliberately broken source raises a GitHub issue and shows 'Needs checking'."),

  h1("9. Decisions for the MD"),
  table(["#", "Decision", "PMO recommendation"], [
    ["D1", "Approve creating a public GitHub repository 's4h-health-jobs-observatory' under the S4H account, pushing the code, and turning on GitHub Pages and the daily workflow", "Approve. Public is required for free Pages and Actions and is consistent with a public good. Data and code are visible; nothing confidential is in them."],
    ["D2", "Copyright holder of the S4H build (LICENSE currently names Solve 4 Health Consulting (Pty) Ltd, all rights reserved)", "Keep S4H as holder of this rebuild; record the MD's personal ownership of the POHF version separately."],
    ["D3", "Web address: the GitHub Pages address now, or jobs.solve4health.co.za (needs a DNS CNAME record at the domain host)", "Start on the GitHub address; move to the S4H subdomain after the pilot."],
    ["D4", "Contact e-mail shown on the site", "A shared address (not a personal one); problem reports go through GitHub issues meanwhile."],
    ["D5", "Conflict of interest and relationship with POHF", "Declare, in line with the S4H/POHF arrangements adopted for Know Your Numbers (6 Dec 2026); offer POHF an oral health view or feed from the S4H Observatory."],
    ["D6", "Legal review before any paid layer", "Brief an IP and privacy attorney once the pilot has three months of data."],
    ["D7", "Lab register entry and a DEC number for Section 2", "Route to the Executive Office (Project 01)."],
  ], [600, 4300, 4738]),
];

const doc = new Document({
  creator: "S4H PMO", title: "S4H-LAB-NAT-HJO-001 Health Jobs Observatory – Lab record v0.2",
  styles: {
    default: { document: { run: { font: "Arial", size: 21 } } },
    paragraphStyles: [
      { id: "Title", name: "Title", basedOn: "Normal", run: { font: "Arial", size: 48, bold: true, color: NAVY }, paragraph: { spacing: { before: 0, after: 80 }, keepNext: true } },
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 28, bold: true, color: NAVY }, paragraph: { spacing: { before: 280, after: 120 }, keepNext: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, run: { font: "Arial", size: 23, bold: true, color: RED }, paragraph: { spacing: { before: 180, after: 80 }, keepNext: true, outlineLevel: 1 } },
    ],
  },
  numbering: { config: [{ reference: "bul", levels: [{ level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 400, hanging: 260 } } } }] }] },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1134, bottom: 1134, left: 1134, right: 1134 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.RIGHT, children: [
      new TextRun({ text: "S4H-LAB-NAT-HJO-001 · v0.2 DRAFT · Internal · Page ", size: 16, color: "4F6470" }),
      new TextRun({ children: [PageNumber.CURRENT], size: 16, color: "4F6470" })] })] }) },
    children: body,
  }],
});
Packer.toBuffer(doc).then(buf => { fs.writeFileSync(process.argv[2], buf); console.log("written", process.argv[2]); });
