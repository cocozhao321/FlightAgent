# Flight DIY Knowledge Base
## 1. Essential Tools

### 1.1 ExpertFlyer (EF)

ExpertFlyer is the cornerstone tool for fare research. Its two primary use cases are:

**Fare Rule Lookup**

Navigate to *Fare Information* and enter the following fields:

| Field | Description |
|---|---|
| Origin / Destination | Departure and arrival airports |
| Point of Sale (optional) | Some airlines publish region-specific fares |
| Outbound / Return Date | Leave return date blank for one-way searches |
| Airline(s) (up to 3) | Leave empty to search all carriers |
| Cabin Class | Filter to avoid wading through economy results when searching premium cabins |
| Sub-class / Fare Basis Code | Usually leave blank to return all options |
| Passenger Type | Adult by default; child/infant discounts can be filtered |
| Currency | Default USD; change as needed |
| Date Range vs. Specific Date | "Show all fares" covers the next 12 months; "Travel date" shows only fares valid on the searched date |

Results table columns (left to right): Fare Basis Code → Airline → Booking Class → One-way/Round-trip → Base Fare (pre-tax) → Cabin → Valid Travel Dates → Advance Purchase Requirement → three clickable icons for **Fare Rules**, **Routing Rules**, and **Other Airline Sub-class Requirements**.

**Sub-class Seat Availability**

Navigate to *Flight Availability* and enter:

| Field | Notes |
|---|---|
| Origin / Destination / Stopover (optional) | |
| Date & Time | Return date optional |
| Airline code(s) | Leave blank for all carriers |
| Alliance filter, codeshare/interline toggles | Optional refinements |
| Sub-class letter filter | Leave blank to show all |
| Show connecting options | Toggle on/off |
| Point of Sale | Rarely needed |

Results show each flight with booking classes and remaining seat counts (e.g., `I9` = 9 I-class seats). When designing a multi-segment itinerary, **every segment must have at least one seat in the required booking class** before attempting to ticket.

> **Note:** EF's mileage award availability search has been largely deprecated; its fare rule and seat availability features are its current strengths.

---

### 1.2 ITA Matrix

ITA Matrix is the fastest and most complete fare-pricing tool available. It can price complex itineraries that OTA search engines time out on, and it is the primary tool for verifying that a designed routing actually prices at the expected fare.

**Basic Search Interface**

| Field | Notes |
|---|---|
| Trip type | Round-trip / One-way / Multi-city |
| Origin / Destination | |
| Advanced Controls | See Sections 1.2a and 1.2b |
| Specific date vs. date range | Date range mode accepts a start date plus trip duration |
| Date offset | Allow results to shift ± a few days |
| Time-of-day preference | Morning / Afternoon / Evening |
| Passengers | Selecting child/senior may reveal discounted fares |
| Max stops | Best controlled via Advanced Controls rather than this field |
| Cabin | When an itinerary mixes cabins, leave unspecified and control via Extension Codes |
| Currency / Point of Sale | |
| Allow nearby airports | E.g., NRT↔HND swap for Tokyo connections |
| Show sellable vs. theoretical minimum | |

Results can be displayed in three modes: full itinerary view, segment-by-segment view, or timeline view (useful for spotting long layovers).

---

#### 1.2a Routing Codes (Advanced Controls — Routing)

Routing Codes constrain airlines, airports, and flight numbers.

| Syntax | Meaning | Example |
|---|---|---|
| `AA` | Marketed on AA (default: marketed carrier) | `AA` |
| `C:AA` | Marketed by AA | `C:AA` |
| `O:AA` | Operated by AA | `O:AA` |
| `N` or `F` | Non-stop only (N = true nonstop; F = nonstop allowing technical stops) | `N` |
| `ICN` | Must connect via Incheon | `ICN` |
| `X` | Any connecting airport | `X` |
| `MU583` | Specific flight number only | `MU583` |
| `sea,sfo` | Connect via Seattle **or** San Francisco | `sea,sfo` |
| `icn sea` | Connect via Incheon **then** Seattle (in order) | `icn sea` |
| `~TPE` | Exclude Taipei Taoyuan as a connection | `~TPE` |
| `DL+` | Any Delta flight (direct or connecting) | `DL+` |
| `AA1-1000` | Only AA flight numbers 1–1000 | `AA1-1000` |
| `dl af ro` | Any one of Delta, Air France, or Tarom | `dl af ro` |

---

#### 1.2b Extension Codes (Advanced Controls — Faring)

Extension Codes force ITA to price against a specific fare rule.

**Syntax:**
```
F CC.AAA+BBB.FFFFFF
```

- `F` = Fare (required prefix, followed by a space)
- `CC` = 2-letter IATA code of the fare-filing carrier
- `AAA+BBB` = Fare origin + destination (IATA codes)
- `FFFFFF` = Fare Basis Code (FBC)

All three components are optional individually; at minimum supply one. Omit unused components entirely (do not leave empty placeholders).

**Examples:**

| Code | Meaning |
|---|---|
| `F AC..` | Fare filed by Air Canada |
| `F .LAS+HKG.` | Fare origin LAS, destination HKG |
| `F ..KLXV80BA` | Specific FBC |
| `F AC.LAS+HKG.KLXV80BA` | All three specified |

**When to use Extension Codes:**

1. **Targeting a specific booking class** — Search engines default to the lowest available sub-class. Use Extension Codes when you need a higher sub-class (e.g., for earning more miles or qualifying for a challenge).
2. **Complex multi-stop itineraries** — Multi-city searches without Extension Codes often fail to match a specific fare rule, time out, or return wrong cabin combinations. Specifying the FBC forces ITA to price correctly. In these cases, specify the routing per segment in Routing Codes and the FBC in Extension Codes, but leave the cabin field blank (the fare rule governs cabin, not the UI dropdown).

---

### 1.3 Google Flights

Best for initial price discovery. Key features:
- Fast response times
- Historical price trends for specific routes and dates
- "Explore" mode shows the cheapest fares to any destination over the coming months

**Typical workflow:** Use Google Flights to identify attractive prices → confirm fare rules in ExpertFlyer → design the itinerary → price in ITA Matrix → ticket.

**Limitation:** Some airline/route combinations are suppressed; results are incomplete. Do not rely on it alone for complex itineraries.

---

### 1.4 Aggregator Sites (Skyscanner, Kayak, Momondo)

Useful for comparing prices across multiple booking platforms. If the price is close to the airline's own website, book directly with the airline to avoid third-party change/refund complications.

---

### 1.5 Route Network Tools

**FlightConnections** — Interactive map showing all direct routes from any airport; also visualises a specific airline's full network.

**Variflight** — Better accuracy for Chinese carriers; displays codeshare and technical-stop routes, which matter for certain fare rules.

---

### 1.6 Great Circle Map Tools

**greatcirclemap.com** — Simple interface, attractive output. Missing some newer airports (e.g., Beijing Daxing).

**gcmap.com** — More complete airport database; supports advanced styling (line weight, colour, font). Base map aesthetics are plainer and projections can distort.

---

## 2. Fare Rule Concepts

### 2.1 Fare Rule Structure

A complete fare rule consists of the following categories. **A ticket must satisfy every applicable section, and every segment must have the required booking class available**, before the fare can be issued.

#### 2.1a Routing Restrictions

| Rule Section | What It Controls |
|---|---|
| **Flight Application** | Which airline(s) and flight numbers are permitted or prohibited on each journey region |
| **Stopovers** | Whether stopovers are allowed, where, how many, and for how long |
| **Transfers** | How many connections are permitted per region; whether Surface Sectors (ground transport gaps) are allowed |

#### 2.1b Time Restrictions

| Rule Section | What It Controls |
|---|---|
| **Day/Time** | Required day(s) of week for travel |
| **Seasonality** | Travel must fall within defined date windows; may apply to the long-haul departure, origin departure, or first international segment |
| **Blackout Dates** | Specific dates excluded even when Seasonality conditions are met |
| **Advance Purchase** | Minimum lead time required between ticketing and travel |
| **Travel Restrictions** | Additional date/time limitations beyond Seasonality |
| **Sales Restrictions** | Latest ticketing deadline (regardless of travel date); specifies which airline(s) must issue the ticket |

#### 2.1c Other Important Sections

| Rule Section | What It Controls |
|---|---|
| **Surcharges** | Extra charges for specific airlines, connection points, or travel periods |
| **Penalties** | Change and refund fees |
| **HIP/Mileage Exceptions** | Whether Higher Intermediate Point (HIP) checks or mileage add-ons are waived |

---

### 2.2 Stopover vs. Transfer

| Term | Definition |
|---|---|
| **Transfer (Layover/Connection)** | Connection of less than 24 hours at an intermediate point |
| **Stopover** | Stay of 24 hours or more at an intermediate point |

On US domestic itineraries, connections under 4 hours are typically treated as transfers; over 4 hours as stopovers.

A stopover turns an intermediate city into a mini-destination within a single ticket, often at little or no additional cost — making it one of the most powerful tools for maximising a fare's value.

---

### 2.3 Open-Jaw

An open-jaw exists when the origin of one flight does not match the destination of the connecting flight in a trip.

| Type | Example |
|---|---|
| **Origin open-jaw** | Outbound: PVG→SYD; Return: SYD→PEK (departure cities differ) |
| **Destination open-jaw** | Outbound: PVG→SYD; Return: MEL→PVG (arrival cities differ) |
| **Double open-jaw** | Both origin and destination differ between outbound and return |
| **Combined stopover + open-jaw** | E.g., PVG→LAX (stopover) →SCL / BUE→MIA (stopover)→SEA→PVG |

The ground segment between the two "open" points is called a **Surface Sector** and is not flown; passengers arrange their own transport.

---

### 2.4 Embedded Surface Sector (ES) vs. Fare Break Surface Sector (FBS)

These concepts apply when a fare rule permits ground segments within the ticketed routing.

| Concept | Definition |
|---|---|
| **Embedded Surface Sector (ES)** | A ground segment inserted mid-routing (e.g., fly to Denver, travel overland to Vancouver, then fly onward). Both the surface start and end point are within the ticketed routing. |
| **Fare Break Surface Sector (FBS)** | The outbound journey does not reach the ticketed destination, or the return journey does not originate from the ticketed origin — yet the routing still qualifies under the fare rule. The surface segment is at the fare break point. |

ES stops count as stopovers and typically trigger stopover fees. FBS stops, when permitted, may not count as stopovers and can therefore reduce overall cost.

---

### 2.5 Maximum Permitted Mileage (MPM)

Some fare rules use a **routing-by-mileage** system instead of specifying permitted connecting points. The fare grants a total mileage budget (MPM); routings within budget are permitted, and routings that exceed it are subject to surcharges or may be invalid.

**Surcharge tiers (typical):**

| Total Miles Flown (X) | Surcharge |
|---|---|
| X ≤ 1.00 × MPM | No surcharge |
| X ≤ 1.05 × MPM | Base fare × 1.05 |
| X ≤ 1.10 × MPM | Base fare × 1.10 |
| X ≤ 1.15 × MPM | Base fare × 1.15 |
| X ≤ 1.20 × MPM | Base fare × 1.20 |
| X ≤ 1.25 × MPM | Base fare × 1.25 |
| X > 1.25 × MPM | Cannot ticket |

> **Important:** Surface Sectors count toward the total mileage even though no flight occurs. A routing that appears to be within MPM can breach it once the surface segment distance is added.

MPM-based fares offer more routing creativity than fixed-routing fares. The surcharge impact is modest on low base fares (economy) but can be significant on expensive business/first class fares.

---

### 2.6 Higher Intermediate Point (HIP)

When a stopover is added to a routing, the fare rule checks whether the base fare between any sub-journey (origin→stopover or stopover→destination) is higher than the base fare for the full origin→destination journey.

- If it is **higher**, and the fare has **no HIP waiver**, the ticket reprices to the higher sub-journey fare.
- If the fare includes a **HIP/Mileage Exception**, this check is skipped.

**Implication:** Before adding a stopover, verify whether the stopover triggers a HIP reprice — it can significantly increase the total base fare.

---

## 3. Common Pitfalls

### 3.1 Stale Cache

Search engines cache fare data. A fare visible in search results may be based on a recently expired fare rule or a booking class that sold out moments earlier. Always confirm availability and fare rule validity in ExpertFlyer before attempting to ticket.

### 3.2 Married Segments

**Definition:** When two or more consecutive segments with a layover under 24 hours are bundled by the airline into a single inventory unit, they are called married segments. Availability is only released (or withheld) for the **combined** routing — not for the individual segments independently.

**Why this matters:**

- Checking each segment individually in ExpertFlyer may show availability on each flight.
- When attempting to ticket the combined routing, the airline's system finds no inventory for the married bundle and declines the booking.

**Rule of thumb:** Always search married segment groups as a single query. Use stopovers (≥24 hours) to break a long routing into independently-searchable sections. Never split a routing at a connection point under 24 hours when checking seat availability.

**Detection:** If ITA Matrix or an airline website returns a "no seats available" or "fare not available" error on a routing where ExpertFlyer shows availability on each individual segment, married segments are the likely cause.

---

## 4. Workflow Summary

```
1. DISCOVER    Google Flights / aggregators → identify attractive price or route

2. CONFIRM     ExpertFlyer (Fare Information) → read full fare rules
               Check: routing, stopover policy, seasonality, advance purchase,
               sales restrictions, HIP/mileage exceptions, penalties

3. DESIGN      Draft itinerary satisfying all fare rule requirements
               Note: stopovers vs. transfers, open-jaw points, MPM budget

4. VERIFY      ExpertFlyer (Flight Availability) → confirm booking class
               availability on every segment
               Search married segment groups as a single query
               Use ≥24-hour breaks to split independent searches

5. PRICE       ITA Matrix → use Routing Codes + Extension Codes (FBC) to
               price the exact itinerary; confirm total fare matches expectation

6. TICKET      Airline website or authorised agent
               Book directly with the airline when possible
```

---

## 5. Glossary

| Term | Definition |
|---|---|
| **Fare Basis Code (FBC)** | Alphanumeric code identifying a specific fare rule; the first letter is usually the booking class |
| **Booking Class / Sub-class** | Letter code controlling how many seats the airline allocates to a fare tier (e.g., I, R, Z) |
| **Stopover** | ≥24-hour stay at an intermediate point |
| **Transfer / Connection** | <24-hour connection at an intermediate point |
| **Open-jaw** | A trip where origin and/or destination of outbound and return segments differ |
| **Surface Sector** | An overland gap in a ticketed itinerary (passenger arranges own transport) |
| **ES (Embedded Surface Sector)** | Surface sector inserted mid-routing |
| **FBS (Fare Break Surface Sector)** | Surface sector at the fare origin or destination break point |
| **MPM (Maximum Permitted Mileage)** | Mileage budget granted by a routing-by-mileage fare rule |
| **HIP (Higher Intermediate Point)** | A rule that reprices a ticket to the highest sub-journey fare when a stopover is added |
| **Married Segments** | Consecutive short-connection segments bundled by the airline into a single inventory unit |
| **ITA Matrix** | Google-owned fare-pricing search tool with advanced routing and faring controls |
| **ExpertFlyer (EF)** | Subscription tool for fare rule lookup and booking class availability queries |
