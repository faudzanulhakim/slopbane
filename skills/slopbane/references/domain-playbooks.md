# Domain playbooks: anti-slop per industry

Category grammar (references/category-references.md) covers the
surface type (commerce, dashboard, landing). Domain covers the
*industry* the surface serves: each has trust signals users scan for,
cliches that instantly read as generated, and data that must look
real. Load the matching playbook at DIRECTION alongside the surface
research; record domain-specific refusals in DESIGN.md.

## Fintech / banking / payments
- Trust signals: exact fees in rupiah with decimals where real, license/registration line, security specifics (2FA, encryption standard named), transaction IDs that look issued (mixed alnum, not TX-001).
- Refuse: shield icons everywhere, "aman & terpercaya" without a mechanism, gradient cards mimicking a credit card, round balance numbers (Rp1.000.000 exactly), green-checkmark feature grids.
- Data realism: balances with odd cents, timestamps with seconds, counterparty names that are people and businesses, not "Pengguna A".

## Health / clinic / pharmacy
- Trust signals: doctor credentials with specialty + practice license format, real schedule granularity (Senin 09.00-12.00, not "setiap hari"), queue numbers, BPJS/insurance names spelled correctly.
- Refuse: stock-photo doctor smiling at camera as hero, caduceus/heart-pulse icon soup, pastel mint-everything palette, "layanan terbaik" claims without accreditation names.
- Data realism: drug names generic + dosage, lab values with units and reference ranges.

## Gaming / esports
- Trust signals: patch/version numbers, ping and server region labels, rank names from the actual game, prize pools with exact figures.
- Refuse: neon-on-black by default (the glow centroid is the genre cliche, not a direction), angular clipped corners on every element, "epic/legendary" copy on mundane features, fake player counts (10.000+ pemain online).
- Data realism: usernames with numbers/underscores, KDA decimals, match timestamps.

## F&B / restaurant / cafe
- Trust signals: menu prices that end in real patterns (28.000, 32.500), opening hours with break times, address with landmark, photos of the actual food over stock.
- Refuse: chalkboard costume unless the brand is one, "rasa yang tak terlupakan" copy, menu as image-only PDF, chef-hat icons.
- Data realism: sold-out items marked, portion notes (untuk 2-3 orang), spice levels.

## Education / courses
- Trust signals: curriculum with module counts and durations, instructor names + track record specifics, certificate sample, price with installment math that adds up.
- Refuse: graduation-cap icons, "belajar dari nol sampai mahir" without syllabus, fake student counts (10.000+ siswa), testimonial faces from stock.
- Data realism: lesson titles that name skills, durations in minutes that vary (12:47, not 10:00).

## Property / real estate
- Trust signals: land/building area in m2 with both figures, certificate type (SHM/HGB), price per m2 math visible, KPR simulation with real interest math.
- Refuse: drone-photo-only listings, "lokasi strategis" without distances, gold-on-black luxury costume for mid-range units.
- Data realism: distances in km/minutes to named places, floor plans with dimensions.

## Logistics / shipping / warehouse
- Trust signals: resi/tracking number formats per courier, SLA in hours with cutoff times, weight/volume pricing tiers, hub names.
- Refuse: world-map-with-dots hero, "pengiriman cepat & aman" without SLA numbers, truck icons in circles.
- Data realism: timestamps per scan event, city pairs that exist, weights with decimals.

## Public service / government / NGO
- Trust signals: regulation numbers cited, office hours with service counters, document requirement checklists, complaint channel with response-time commitment.
- Refuse: flag-color gradient headers, handshake stock photos, "melayani dengan sepenuh hati" as the only copy, PDF-only information.
- Data realism: form numbers, queue estimates, named officials with titles.

## How to use

1. At DIRECTION, name the domain next to the surface ("commerce x F&B").
2. Copy the playbook's trust signals into the build spec as required content, not decoration.
3. Add the refusals to DESIGN.md's Refused list verbatim; the detector cannot see domain cliches, the record must.
4. Demo data passes data_realism.py AND the domain's data notes (odd cents, real formats).
