// Quodis Beats license agreement, template v1.
// One template for every tier: clauses that differ for Exclusive use `if lic.is_exclusive`.
// A published version folder is never edited. Changes go into v2 (see ../README.md).
// DRAFT wording, not legal advice: have a music lawyer review it before real buyers get it.

#let ctx = if "context" in sys.inputs {
  json(bytes(sys.inputs.context))
} else {
  json("sample-basic.json")
}
#let sample = sys.inputs.at("sample", default: "0") == "1"
// Set to false once a lawyer has reviewed the wording, before v1 goes to real buyers.
#let draft = true

#let d = ctx.data
#let disp = ctx.display
#let lic = d.license
#let licensor = lic.licensor
#let lim = disp.limits
#let excl = lic.is_exclusive
#let files = disp.files.join(", ", last: " and ")
// "the State of New York", but "New York County, New York" stays as written.
#let venue = if licensor.venue.starts-with("State of ") { "the " + licensor.venue } else { licensor.venue }

#set document(
  title: "Beat License Agreement " + disp.contract_number,
  author: licensor.name,
)
#set page(
  paper: "us-letter",
  margin: (x: 1in, top: 0.9in, bottom: 1in),
  footer: context [
    #set text(size: 8pt, fill: luma(90))
    #disp.contract_number #h(1fr) Page #counter(page).display() of #counter(page).final().first()
  ],
  background: if sample {
    rotate(-35deg, text(size: 96pt, weight: "bold", fill: luma(225))[SAMPLE])
  },
)
#set text(font: "Noto Serif", size: 10pt, lang: "en", region: "us")
#set par(justify: true, leading: 0.6em, spacing: 0.9em)
#set heading(numbering: "1.")
#show heading.where(level: 1): set text(size: 10.5pt, weight: "bold")
#show heading: set block(above: 1.2em, below: 0.6em)

#align(center)[
  #text(size: 15pt, weight: "bold")[#if excl [Exclusive ] else [Non-Exclusive ]Beat License Agreement]
  #v(0.2em)
  #text(size: 10pt)[#lic.name · Contract #disp.contract_number · #disp.contract_date]
  #if draft [
    #v(0.2em)
    #text(size: 8.5pt, weight: "bold", fill: rgb("#b00020"))[DRAFT, pending legal review]
  ]
]

#v(0.6em)

// Plain-language summary: the same terms the store showed before checkout.
#block(fill: luma(245), inset: 10pt, radius: 3pt, width: 100%)[
  #text(weight: "bold")[Summary of your license]
  #v(0.3em)
  #table(
    columns: (auto, 1fr),
    stroke: none,
    inset: (x: 0pt, y: 2.5pt),
    column-gutter: 12pt,
    [Beat], [#d.beat.title],
    [License], [#lic.name#if excl [ (exclusive)] else [ (non-exclusive)]],
    [Licensee], [#d.buyer.legal_name],
    [Files], [#files],
    [Distribution copies], [#lim.distribution_copies],
    [Paid audio streams], [#lim.paid_audio_streams],
    [Music videos], [#lim.music_videos],
    [Monetized video streams], [#lim.monetized_video_streams],
    [Radio stations], [#lim.radio_stations],
    [Live performances for profit], [#lim.for_profit_performances],
    [Sync (TV, film, ads, games)], [#if lic.sync_allowed [Permitted] else [Not permitted]],
    [Publishing split], [Licensee #disp.buyer_publishing_pct% · #licensor.name #lic.producer_publishing_pct%],
    [Credit], [#if lic.credit_required [Required: "#disp.credit_line"] else [Not required]],
    [Term], [#disp.term#if disp.term_end != none [ (until #disp.term_end)]],
    [Price paid], [#disp.price_paid],
  )
]

= Parties
This Beat License Agreement (the "Agreement") is made on #disp.contract_date (the "Effective Date") between *#disp.licensor* (the "Licensor"), the producer of the Beat, and *#d.buyer.legal_name* (#d.buyer.email) (the "Licensee"), for order number #d.order_number.

= Definitions
"Beat" means the instrumental musical composition and sound recording titled "#d.beat.title", including any files delivered under this Agreement. "New Song" means one new musical work created by the Licensee that combines the Beat with the Licensee's own original lyrics, vocals or other material. "Term" means the period set out in Section 11. "Territory" means the world.

= Grant of license
#if excl [
  The Licensor grants the Licensee an exclusive, non-transferable license, in the Territory and for the Term, to use the Beat to create and exploit one New Song. From the Effective Date, the Licensor will not grant any new license to use the Beat to anyone else. The Licensee may add vocals and instruments, and may edit, arrange and remix the Beat for use in the New Song. This Agreement is a license, not a sale or assignment of the Beat.
] else [
  The Licensor grants the Licensee a non-exclusive, non-transferable, non-sublicensable license, in the Territory and for the Term, to use the Beat to create and exploit one New Song within the limits in Section 5. The Licensee may add vocals and instruments, and may edit and arrange the Beat for use in the New Song. This Agreement is a license, not a sale of the Beat.
]

= Files delivered
The Licensor delivers the Beat as: #files. #if lic.audio_tags == 0 [The delivered files carry no audio tags.] else [The delivered files carry #lic.audio_tags audio tag(s).] The files are delivered digitally after payment.

= Usage limits
The Licensee may exploit the New Song within these limits. "Unlimited" means no cap. "Not permitted" means the use is not allowed.

#table(
  columns: (1fr, auto),
  stroke: 0.5pt + luma(180),
  inset: 5pt,
  table.header([*Use*], [*Limit*]),
  [Distribution copies (downloads and physical units sold)], [#lim.distribution_copies],
  [Paid audio streams (for example Spotify, Apple Music)], [#lim.paid_audio_streams],
  [Free, non-monetized downloads], [#lim.free_downloads],
  [Music videos], [#lim.music_videos],
  [Monetized video streams], [#lim.monetized_video_streams],
  [Radio stations], [#lim.radio_stations],
  [Live performances for profit], [#lim.for_profit_performances],
  [Live performances not for profit], [Unlimited],
  [Synchronization in TV, film, advertising or video games], [#if lic.sync_allowed [Permitted] else [Not permitted]],
)

= Restrictions
The Licensee must not: (a) sell, give away, sublicense or distribute the Beat on its own, including as an instrumental, loop, sample, beat pack or stems; (b) claim authorship of the Beat or register the Beat as the Licensee's own work; (c) use the Beat in more than one New Song; (d) use the Beat for synchronization unless Section 5 permits it; (e) use the Beat, or the New Song's instrumental, to train, fine-tune or test any artificial intelligence or machine learning model; or (f) separate the Beat into stems to reuse them in any other work.

= Ownership
The Licensor keeps all right, title and interest, including copyright, in the Beat, both the musical composition and the sound recording. The Licensee owns only the lyrics, vocals and other original material that the Licensee adds to the New Song. #if excl [The exclusivity in Section 3 does not transfer ownership of the Beat to the Licensee.] All rights not expressly granted in this Agreement are reserved by the Licensor.

= Publishing and royalties
The composition of the New Song is shared #disp.buyer_publishing_pct% to the Licensee and #lic.producer_publishing_pct% to #licensor.name, covering both the writer's share and the publisher's share. Each party registers only its own share with its performing rights organization and other collection societies, and the Licensee lists #licensor.name as a co-writer when registering the New Song. Royalties for the Licensor's share are payable to #licensor.name. Neither party may register more than its own share.

= Credit
#if lic.credit_required [
  The Licensee must credit the Licensor as "#disp.credit_line" in the title or metadata of the New Song wherever credits are shown, including streaming services and video descriptions. If the Licensee misses the credit by accident, the Licensee has 10 days after notice to fix it.
] else [
  The Licensee is not required to credit the Licensor, but may do so as "#disp.credit_line".
]

= Content ID and fingerprinting
#if lic.buyer_content_id_allowed [
  The Licensee may register the New Song with YouTube Content ID or another fingerprinting service only if the Beat contains no third-party samples or loops. Licenses that the Licensor granted before the Effective Date stay valid, and the Licensee must release any claim on a use covered by such a license when asked.
] else [
  The Licensee must not register the Beat or the New Song with YouTube Content ID or any other fingerprinting service. Doing so is a material breach of this Agreement. The Licensor may register the Beat and will release claims on the Licensee's licensed uses on request with the order number.
]

= Term and upgrades
#if disp.term_end != none [
  This license starts on the Effective Date and lasts #disp.term, until #disp.term_end. After the Term ends, or once any limit in Section 5 is reached, the Licensee must buy a new license or an upgrade to keep exploiting the New Song. Copies sold within the limits before then do not have to be recalled.
] else [
  This license starts on the Effective Date and has no expiry date.
]

= Exclusive sales
#if excl [
  The Licensor will remove the Beat from sale. Non-exclusive licenses of the Beat granted before the Effective Date stay valid for their own terms, and the Licensee accepts that songs made under them may exist.
] else [
  The Licensor may later grant exclusive rights in the Beat to someone else. If that happens, this license stays valid for its Term and limits.
]

= Warranties
The Licensor warrants that the Beat is original, or that any samples in it are cleared, and that the Licensor has the right to grant this license. The Licensee warrants that the material the Licensee adds to the New Song is original or properly licensed and does not infringe anyone's rights.

= Indemnity
Each party will indemnify the other against third-party claims arising from its own breach of this Agreement or from the material it contributed to the New Song.

= Limitation of liability
To the extent the law allows, the Licensor's total liability under this Agreement is limited to the fee the Licensee paid, #disp.price_paid.

= Termination
If the Licensee breaches this Agreement, the Licensor may give written notice, and email is enough. If the breach is not fixed within 10 days, the Licensor may terminate this Agreement. On termination, the Licensee must stop distributing the New Song and remove it from every service. A breach of Section 6, 9 or 10 is material.

= Delivery and refunds
The Beat is a digital good delivered after payment. Because the files are delivered at once, payments are not refundable except where the law requires a refund.

= Governing law and venue
This Agreement is governed by the laws of the #licensor.governing_law, without regard to its conflict-of-laws rules. Any dispute will be resolved in the state or federal courts located in #venue, and both parties consent to those courts.

= Assignment
The Licensee may not assign or transfer this Agreement without the Licensor's written consent. The Licensor may assign this Agreement.

= Entire agreement and electronic acceptance
This Agreement is the entire agreement between the parties about the Beat and replaces any earlier understanding. If any part of it is unenforceable, the rest stays in effect. It may be changed only in writing. The Licensee accepted this Agreement online at checkout by entering the Licensee's legal name and agreeing to these terms, as recorded below.

= Issue and acceptance
#table(
  columns: (auto, 1fr),
  stroke: none,
  inset: (x: 0pt, y: 2.5pt),
  column-gutter: 12pt,
  [Issued by], [#disp.licensor],
  [Accepted electronically by], [#d.buyer.legal_name (#d.buyer.email)],
  [Accepted at], [#disp.accepted_at],
  [Terms version], [#d.acceptance.terms_version],
  [Contract number], [#disp.contract_number],
  [Order number], [#d.order_number],
  ..if d.stripe_session_id != none { ([Payment reference], [#d.stripe_session_id]) },
)
