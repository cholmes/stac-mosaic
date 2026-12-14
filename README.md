# Mosaic Extension Specification

- **Title:** Mosaic
- **Identifier:** <https://cholmes.github.io/stac-mosaic/v0.1.0/schema.json>
- **Field Name Prefix:** mosaic
- **Scope:** Collection, Catalog, Asset
- **Extension [Maturity Classification](https://github.com/radiantearth/stac-spec/tree/master/extensions/README.md#extension-maturity):** Proposal
- **Owner:** @cholmes

> [!WARNING]
> ## INCUBATING — do not depend on this yet
>
> This is an **experimental draft**, written for the Portolan
> [seamless raster collections](https://github.com/portolan-sdi/tiles.portolan-sdi.org/blob/main/docs/plans/seamless-raster.md)
> effort (decision D1). Field names, semantics and the schema URL will change
> without a deprecation path.
>
> It is **not** published by the [`stac-extensions`](https://github.com/stac-extensions)
> GitHub org, and the identifier above is this repository's own GitHub Pages
> URL, not a `stac-extensions.github.io` one. The intended path is:
>
> 1. **here** — drafted fully against real catalogs, which is what this
>    repository is;
> 2. **[portolan-spec `incubating/`](https://github.com/portolan-sdi/portolan-spec/issues/326)**
>    — adoption as a Portolan incubating spec, where it gets exercised by a
>    real tiler and a real browser;
> 3. **the `stac-extensions` org** — on graduation, with the identifier
>    becoming `https://stac-extensions.github.io/mosaic/vX.Y.Z/schema.json`.
>
> On that migration, the only change to a catalog is the string in
> `stac_extensions`; `mosaic:` field names are chosen to survive it. No PR has
> been opened against any third-party catalog on the strength of this draft.

## What this extension does

A raster STAC Collection is usually browsed one Item at a time. A user who
wants **a map** wants something else: the whole collection, drawn seamlessly,
at a sensible default moment in time, with a control to change that moment.
Three pieces of information are missing from STAC today, and this extension
adds exactly those three:

1. **Which property cuts the collection into time slices** — the item property
   whose distinct values partition the collection into mosaics that can each
   be drawn as one layer (NAIP's `naip:year`). Without it a tiler cannot know
   that `naip:year` is the axis and `naip:state` is not.
2. **Which sibling collections are one series** — when a publisher models each
   slice as its own Collection (FTW's 2017–2025), how those collections say
   they are slices of one thing and which slice each one is.
3. **What to draw by default** — "the latest slice", or a predicate and an
   ordering ("the most recent scene with less than 20% cloud"), in a
   vocabulary that a tiler can push into SQL and a browser can evaluate
   row-by-row over the same stac-geoparquet item mirror.

It deliberately does **not** define how to render pixels (that is the
[render extension](https://github.com/stac-extensions/render)), where the item
table lives (that is the `collection-mirror` asset role), or where the
low-zoom image lives (that is the `overview` asset role). See
[Relationship to existing machinery](#relationship-to-existing-machinery).

- Examples:
  - [`examples/naip-sliced-collection.json`](examples/naip-sliced-collection.json) — one flat collection, sliced by a declared item property
  - [`examples/ftw-series-collections.json`](examples/ftw-series-collections.json) — one collection that is one slice of a series
  - [`examples/ftw-series-root-catalog.json`](examples/ftw-series-root-catalog.json) — the series root above it
  - [`examples/s2-selection-only.json`](examples/s2-selection-only.json) — a selection predicate with no server mosaic at all
- [JSON Schema](json-schema/schema.json)
- [Changelog](CHANGELOG.md)

## Who should use this

| You publish | Use |
|---|---|
| One Collection of wall-to-wall rasters re-flown periodically, with the period in an item property | `mosaic:slice_property` + `mosaic:slice_type`, and `mosaic:default` to say which period opens first |
| One Collection per period, as siblings under a common parent | `mosaic:series` + `mosaic:slice` on each sibling, and `mosaic:default` on the parent |
| A large archive of overlapping collects where no single mosaic is meaningful | `mosaic:overlap: true` and `mosaic:default` with `filter` and `sortby` — the server builds nothing, the client selects |
| A single COG, or a collection nobody wants drawn as one layer | nothing. This extension has no content for you. |

Nothing here is required of any collection. A collection that omits it is not
non-conformant; a client simply has to guess, which is the situation today.

## Fields

The fields in the table below can be used in these parts of STAC documents:

- [x] Catalogs — only as the root of a series of slice collections
- [x] Collections
- [ ] Item Properties (incl. Summaries in Collections)
- [x] Assets — only `mosaic:slice`, on a Collection asset
- [ ] Links
- [ ] Bands

| Field Name              | Type                                                  | Description |
| ----------------------- | ----------------------------------------------------- | ----------- |
| `mosaic:assets`         | \[string]                                              | **REQUIRED on a Collection.** The **item** asset keys that may be mosaicked, in publisher preference order; the first is the default. Resolved against `item_assets`, not against the collection's own `assets`. |
| `mosaic:slice_property` | string                                                 | The item property whose distinct values partition this collection into slices, e.g. `naip:year`. Requires `mosaic:slice_type`. |
| `mosaic:slice_type`     | string                                                 | **REQUIRED when any slice value is declared.** The type, and therefore the ordering, of slice values: `integer`, `string`, `date` or `datetime`. See [Slice values and ordering](#slice-values-and-ordering). |
| `mosaic:slice`          | string \| integer                                      | On a **Collection**: this collection's own slice value within its series; requires `mosaic:series` and `mosaic:slice_type`. On an **Asset**: the slice this asset depicts, for a per-slice overview. |
| `mosaic:series`         | string                                                 | The identifier of the series this document belongs to or roots. Every member of one series carries the same value. |
| `mosaic:overlap`        | boolean                                                | Whether items **within one slice** may redundantly cover the same location. `false` means they tile the area and any item covering a point is as good as any other. Defaults to `true`. |
| `mosaic:default`        | [Default Selection Object](#default-selection-object)  | What a client should draw before the user chooses anything. |

A Collection using this extension MUST carry `mosaic:assets` and at least one
of `mosaic:slice_property`, `mosaic:slice`, `mosaic:series` or
`mosaic:default` — otherwise it says nothing.

A Catalog using this extension is a **series root** and MUST carry
`mosaic:series` and `mosaic:slice_type`. It MAY carry `mosaic:assets`,
`mosaic:overlap` and `mosaic:default` as series-wide facts. It MUST NOT carry
`mosaic:slice_property` or `mosaic:slice`, which belong to the collections
themselves.

### Additional field information

#### `mosaic:slice_property`

Names an **existing** item property. This extension defines no item field: for
NAIP the slice property is `naip:year`, which the publisher already writes and
already has in its item mirror's schema. A slice property MUST be a property
every item carries, and SHOULD be one the collection already summarizes.

A slice is a *semantic* partition — a set of items the publisher wants drawn
as one layer. It is not a physical partition. The Sentinel-2 example is
year-partitioned Parquet (`partition:keys: [{"name": "year", …}]`) and still
declares no slice property, because a year of Sentinel-2 is not a thing anyone
would draw as one layer; the partitioning exists for row-group pruning.
Declaring `partition:keys` does not imply a slice property, and a slice
property need not match any partition key.

The collection SHOULD provide the slice values in `summaries` under the slice
property's own name, as a value **list** (not a range), so a client can
populate a year picker without scanning the mirror:

```json
"summaries": { "naip:year": [2021, 2022, 2023, 2024, 2025] }
```

That summary is a hint. The item mirror is normative: a client that needs a
value guaranteed to exist MUST get it from the items.

#### `mosaic:assets`

`mosaic:assets` names **item** asset keys, which is unusual and deliberate.
The thing being mosaicked lives on every item, so the only collection-level
handle on it is `item_assets`. A tiler asked to serve a mosaic of a collection
has no other way to learn that NAIP's pixels are under `image`, FTW's under
`data` and Sentinel-2's under `visual`.

Each key SHOULD be present in the collection's `item_assets`. It is an array,
in preference order, because a collection may offer more than one drawable
asset (true-color and false-color, field and boundary probability); the first
entry is what a client draws when the user has expressed no preference.

#### `mosaic:overlap`

The distinction that decides whether a server-side mosaic is even meaningful:

- `false` — within a slice, items tile the covered area, with at most
  incidental edge overlap. Any item covering a point is equivalent, so the
  mosaic is well defined without a sort, and one stable tile URL per slice is
  a complete answer. NAIP quarter-quads and FTW's UTM grid are both `false`.
- `true` (the default) — within a slice, many items may cover the same point
  and differ in date, cloud or quality. Selection is the whole problem, and
  for an archive of tens of millions of scenes no single mosaic exists worth
  building. Sentinel-2, Planet collects and OpenAerialMap are `true`.

The default is `true` because it is the conservative reading: a client that
has not been told the items tile must assume selection matters.

`mosaic:overlap` describes arrangement **within** one slice. Items in
*different* slices of the same collection normally do overlap — that is what a
re-flight is — and when a default selection spans slices (see below) the sort
order is what resolves them.

### Slice values and ordering

`mosaic:slice_type` fixes both the JSON type of a slice value and the total
order over slice values. "Latest" always means the greatest value under that
order.

| `mosaic:slice_type` | JSON type | Order | "Latest" is |
|---|---|---|---|
| `integer` | integer | numeric ascending | the largest number |
| `date` | string, RFC 3339 `full-date` (`2024-07-01`) | chronological | the last date |
| `datetime` | string, RFC 3339 `date-time` (`2024-07-01T00:00:00Z`) | chronological | the last instant |
| `string` | string | byte-wise ascending over the UTF-8 encoding | the last string — **meaningless unless the strings happen to sort chronologically** |

`string` exists because not every useful slice property is temporal (a
mosaic per sensor, per processing baseline, per tier). For a `string` slice
type a publisher SHOULD NOT use `"slice": "latest"`; name the slice explicitly
instead.

`"latest"` is a **reserved value** of `mosaic:default.slice`. A `string`-typed
slice property MUST NOT use `"latest"` as an actual slice value.

In v0.1.0 a Collection declares a slice property **or** is itself a slice of a
series, never both — one `mosaic:slice_type` cannot type two different sets of
values. See [Open questions](#open-questions).

### Default Selection Object

`mosaic:default` is what a client draws before the user has chosen anything.
On a series root it also chooses which sibling collection that is.

| Field Name    | Type                              | Description |
| ------------- | --------------------------------- | ----------- |
| `slice`       | string \| integer                 | The slice to show: the reserved string `"latest"`, or an explicit slice value typed per `mosaic:slice_type`. Omitted, the selection spans every slice. |
| `filter`      | string                            | A predicate over item properties, restricting which items take part. See [The CQL2-text subset](#the-cql2-text-subset). |
| `filter-lang` | string                            | The language of `filter`. The only permitted value in v0.1.0 is `cql2-text`, which is also the default. Requires `filter`. |
| `sortby`      | \[[Sort Object](#sort-object)]    | The order in which candidate items are considered, as in the [STAC API sort extension](https://github.com/stac-api-extensions/sort). Omitted, the order is unspecified and a client MAY use any. |

At least one of the four MUST be present.

#### Sort Object

| Field Name  | Type   | Description |
| ----------- | ------ | ----------- |
| `field`     | string | **REQUIRED.** An item property name, **without** a `properties.` prefix — the same spelling used in `filter` and in the item mirror's column names. |
| `direction` | string | `asc` or `desc`. Defaults to `asc`. |

The STAC API sort extension tolerates a `properties.` prefix on `field`. This
extension does not, because the same name has to work as a CQL2 property
reference in `filter` and as a column name in the item mirror, and one
spelling with no prefix is the only one that works in all three places.

#### The selection rule

> For a location, the selected item is the **first** item, in `sortby` order,
> whose footprint contains that location, among the items of the selected
> slice that satisfy `filter`.

One rule covers both tiers of the ladder, and the difference between them is
in the data rather than in the metadata:

- Where `mosaic:overlap` is `false`, exactly one item of a slice contains any
  given location, so the rule degenerates to "the whole slice" and a server
  can bake it into one mosaic and one tile URL.
- Where `mosaic:overlap` is `true`, many items contain the location, so the
  rule is a genuine per-location choice and a client evaluates it live.

This is deliberately the same first-match-wins composition that `mosaic.json`
and GDAL tile indexes already use, so a tiler implements "the default view"
with the ordering it already has.

Two consequences worth stating:

- With no `slice`, the selection spans slices. That is often what a publisher
  actually wants: NAIP's latest *slice* (2025) is only 114,119 of 245,554
  quads, because NAIP re-flies a rotating subset of states each year, so
  `"slice": "latest"` would draw a map with most of the country missing. Its
  honest default is a cross-slice sort — the most recent flight *per
  location*, which is exactly the picture the collection's national overview
  COG already shows.
- `sortby` and `filter` apply equally to the scene-interactive case, where
  there is no server mosaic at all. The Sentinel-2 example carries no slice
  and no mosaic — only a filter and an order — and a client evaluates it
  against the viewport. **The default view is a saved query.**

### The CQL2-text subset

`filter` is [CQL2-Text](https://docs.ogc.org/is/21-065r2/21-065r2.html)
(OGC 21-065r2), restricted so that the same string can be pushed into SQL over
a stac-geoparquet item mirror *and* evaluated row-by-row in a browser. Both
sides of that must be true, so the subset is the intersection, not the union.

**Required** — a conforming client MUST support, and a publisher MUST NOT
exceed, the following. In OGC's own conformance-class terms this is *Basic
CQL2* plus *Advanced Comparison Operators* in the *CQL2 Text encoding*,
further restricted to property-against-literal comparisons.

| Construct | Form |
|---|---|
| Logical | `A AND B`, `A OR B`, `NOT A`, parentheses |
| Comparison | `prop = v`, `prop <> v`, `prop < v`, `prop <= v`, `prop > v`, `prop >= v` |
| Null | `prop IS NULL`, `prop IS NOT NULL` |
| Membership | `prop IN (v1, v2, …)`, `prop NOT IN (…)` |
| Range | `prop BETWEEN lo AND hi` |
| Pattern | `prop LIKE 'pat'`, `prop NOT LIKE 'pat'` (`%` and `_` wildcards) |
| Literals | numbers, single-quoted strings, `TRUE`/`FALSE`, and the instant literals `DATE('2024-07-01')` and `TIMESTAMP('2024-07-01T00:00:00Z')` |
| Property names | a bare identifier; a colon is a legal identifier character in CQL2, so `eo:cloud_cover < 20` needs no quoting. Double-quoted identifiers are also legal. |

**Excluded** — a publisher MUST NOT use these in `filter`, and a client MAY
reject a `filter` containing them rather than silently drawing the wrong
thing:

| Excluded | Why |
|---|---|
| Spatial operators (`S_INTERSECTS`, …) | The viewport does spatial filtering. Baking geometry into a default view makes the default wrong everywhere else. |
| Temporal operators (`T_INTERSECTS`, `INTERVAL`, …) | A time *window* belongs in the slice, or in the user's own time control; `sortby` on `datetime` covers "most recent". Instant literals stay, the operators go. |
| Property-to-property comparison | Not expressible in the client-side predicate model, and not pushable to a row-group pruner. |
| Arithmetic and functions (incl. `CASEI`, `ACCENTI`) | Same reason. `CASEI(a) LIKE CASEI(b)` is a reasonable future addition; it maps to an `ilike` the client model already has. |
| Array operators | No STAC property this is aimed at is an array worth filtering on. |
| `cql2-json` | One language means one parser in every client, and these predicates are short enough that the text form is the one a reviewer can read. |

Note that OGC's queryables mechanism does not apply: there is no API in front
of a static catalog. A property named in `filter` MUST be a column of the
collection's item table (its `collection-mirror` asset, or the Parquet its
`partition:glob` matches), and SHOULD appear in `table:columns`.

#### Evaluating it on both sides

The subset is exactly what both target implementations already do. For
reference, mapping to DuckDB over the item mirror and to the structured
predicate model in [`@cngeo/extract-core`](https://github.com/cholmes/cng-map-widgets/blob/main/packages/extract-core/src/predicate.js):

| CQL2-text | DuckDB SQL | `@cngeo/extract-core` `op` |
|---|---|---|
| `a = 1` | `a = 1` | `=` |
| `a <> 1` | `a <> 1` | `!=` |
| `a < 1` / `<=` / `>` / `>=` | same | `<` / `<=` / `>` / `>=` |
| `a IS NULL` / `IS NOT NULL` | same | `is_null` / `is_not_null` |
| `a IN (1, 2)` / `NOT IN` | same | `in` / `not_in` |
| `a BETWEEN 1 AND 2` | same | `between` |
| `a LIKE 'x%'` / `NOT LIKE` | same | `like` / `not_like` |
| `A AND B` / `OR` / `NOT A` | same | `and` / `or` / `not` |
| `TIMESTAMP('2024-07-01T00:00:00Z')` | `TIMESTAMP '2024-07-01T00:00:00Z'` | a `Date` literal |

**One known divergence, and the publisher has to avoid it.** SQL's
three-valued logic and the client model's two-valued logic agree on every bare
predicate — a row whose `eo:cloud_cover` is NULL fails `eo:cloud_cover < 20`
on both sides — but they disagree under an explicit `NOT`. In SQL,
`NOT (eo:cloud_cover < 20)` over a NULL is `UNKNOWN` and the row is dropped;
in the client model `not` of `false` is `true` and the row is kept. A publisher
SHOULD therefore write null handling out loud:

```text
eo:cloud_cover IS NOT NULL AND eo:cloud_cover < 20
```

rather than wrapping a possibly-null comparison in `NOT`. A client SHOULD
implement `NOT` with SQL semantics (propagate unknown) where it can.

## Series of collections: fields, not a new link relation

A publisher who models each slice as its own Collection needs two things said:
*these collections are one series*, and *this one is slice 2024*. The two
candidate mechanisms are a new `rel` type, and prefixed fields. This extension
uses **fields** — `mosaic:series` and `mosaic:slice` — and defines no new link
relation. The reasoning, since it is the kind of choice a reviewer should be
able to argue with:

1. **The slice value is a typed, ordered scalar.** The hard question is not
   "which collections are siblings" but "which sibling is latest", and that is
   a comparison over values. A link cannot carry an ordered typed value
   without inventing link fields, which is a field mechanism wearing a link's
   clothes.
2. **The common client already holds the document.** A browser has opened one
   collection and wants to draw it. With fields, it knows its own slice and
   its series from the bytes it has. With links, "which slice am I?" costs a
   fetch of the series resource and a scan of its children.
3. **STAC already has the navigation.** `parent` and `child` connect FTW's
   nine year-collections to their catalog today, with no change. A `series`
   rel would duplicate `parent` on every one of these layouts, and a
   `sibling` rel would be O(n²) links.
4. **Fields summarize and query; links do not.** `mosaic:slice` can be a
   column in a catalog index or a stac-geoparquet collection table, and a
   value in `summaries`. A link relation can be none of those.
5. **A new `rel` value wants registration.** Fields carry their namespace in
   their prefix; a `rel` type is a flat global token that should go through
   IANA or the STAC link-relation list to be well behaved. For an incubating
   draft that is a cost with no matching benefit.

Concretely, membership works like this:

- Every member Collection carries `mosaic:series` (the same string), its own
  `mosaic:slice`, and `mosaic:slice_type`. Members MUST agree on
  `mosaic:slice_type`, and SHOULD agree on `mosaic:assets`.
- The members SHOULD share a common `parent`, and that parent SHOULD be the
  **series root**: a Catalog or Collection carrying the same `mosaic:series`
  with no `mosaic:slice` of its own. That is where `mosaic:default` belongs,
  because "latest" is a statement about a set of slices and no single member
  can make it.
- A client resolving the series walks the root's `child` links and keeps the
  children whose `mosaic:series` matches. The shared `mosaic:series` value,
  not co-parentage, is what makes them a series — a parent catalog is free to
  hold unrelated collections alongside.

The repetition of `mosaic:series` and `mosaic:slice_type` on every member is
deliberate: each Collection document stays self-describing, which is the whole
reason for preferring fields in the first place.

## Relationship to existing machinery

This extension adds three facts and reuses everything else. What it
explicitly does **not** redefine:

| Existing machinery | What it already does | What this extension adds |
|---|---|---|
| The **`collection-mirror` asset role** ([Portolan formats spec](https://github.com/portolan-sdi/portolan-spec/blob/main/specs/portolan/formats.md#item-mirror)) | Registers the stac-geoparquet item mirror as a collection asset, media type `application/vnd.apache.parquet`. One range request, no API. | Nothing. `mosaic:slice_property`, `filter` and `sortby` are all evaluated **against that mirror**, and the extension defines no field pointing at it. It is role-resolved, not key-resolved — which matters, because three of the five catalogs surveyed for this draft carry their mirror under `data` or `stac-items` instead, and NAIP publishes two Parquet assets of which only one is the mirror. |
| The **`overview` asset role** ([Portolan formats spec](https://github.com/portolan-sdi/portolan-spec/blob/main/specs/portolan/formats.md#collection-overviews)) | A collection-level COG with roles `["visual", "overview"]` that draws the whole collection at low zoom, and SHOULD carry a `datetime` or `start_datetime`/`end_datetime`. | Only `mosaic:slice` on an asset, so a collection with several overview COGs can say which slice each one depicts. Matching an integer slice value like `2024` to an overview through datetimes alone is guesswork; one field removes it. An overview COG remains a SHOULD, and a client MUST degrade without one. |
| The **[render extension](https://github.com/stac-extensions/render)** | `renders`: how pixels become an image — `rescale`, `colormap`, `expression`, `resampling`, `bidx`. | Nothing about pixels. `mosaic:assets` supplies the missing half: the **item** asset key a collection-level `renders` entry refers to. See the note below. |
| **`item_assets`** | Declares the assets every item carries. | `mosaic:assets` names keys in it. The extension does not duplicate type, roles or bands. |
| **Zoom ranges** | Nothing — render v2 removed `minmax_zoom` on purpose and points at the [Maps extension](https://github.com/stac-extensions/maps). | Nothing. A tiler should derive native zoom from `gsd` / `proj:transform`, not from a field here. |

### The `renders`-against-`item_assets` question

A mosaicked collection SHOULD carry a `renders` entry whose `assets` names the
item asset key, because that is the publisher's only handle on how its mosaic
gets drawn. But the render extension's prose says the referenced assets "MUST
be local assets defined in the same item", which a collection-level `renders`
cannot satisfy.

Its published v2.1.0 **schema** is friendlier than its prose: the Collection
branch requires that either `assets` or `item_assets` be present, which only
makes sense if `renders` on a Collection is allowed to refer to `item_assets`.
The NAIP and FTW examples here do exactly that and validate cleanly against
both the render schema and STAC 1.1.0 core.

This extension does not resolve the ambiguity — it is the render extension's
to resolve, and raising it upstream is tracked in
[portolan-spec#326](https://github.com/portolan-sdi/portolan-spec/issues/326).
What this extension contributes is `mosaic:assets`: an unambiguous,
collection-level statement of which item asset key is being mosaicked, which a
tiler can use whether or not the `renders` question is ever settled.

## The three worked examples

Every value in these files is taken from a live catalog; the modifications are
listed per example. They are examples of the extension, not endorsed catalog
metadata — no PR has been opened against any of these catalogs.

### [`naip-sliced-collection.json`](examples/naip-sliced-collection.json) — one collection, a declared slice property

Derived from
[`nthh.github.io/data-publications/naip`](https://nthh.github.io/data-publications/naip/collection.json):
245,554 quarter-quad items, wall-to-wall nationally, no per-year collections.
This is the case the ecosystem has no answer for.

```json
"mosaic:assets": ["image"],
"mosaic:slice_property": "naip:year",
"mosaic:slice_type": "integer",
"mosaic:overlap": false,
"mosaic:default": {
  "sortby": [
    { "field": "naip:year", "direction": "desc" },
    { "field": "datetime", "direction": "desc" }
  ]
}
```

Worth looking at:

- **The default is not `"slice": "latest"`,** and that is the most useful thing
  in this file. Counted from the live mirror, the slices hold 6,032 / 5,116 /
  14,370 / 105,917 / 114,119 quads for 2021–2025: NAIP re-flies a rotating
  subset of states, so the latest slice is 46% of the collection and a national
  map built from it is mostly holes. The cross-slice sort gives the most recent
  flight *per location* — which is precisely what the collection's existing
  `national-latest.tif` overview depicts ("latest flight of each state").
  Per-year mosaics are still what `mosaic:slice_property` is for; they are the
  year picker, not the opening view.
- **The item mirror's role is corrected.** The live collection publishes
  `naip.parquet` under `"roles": ["data"]`, discoverable only by knowing the
  key `quads`, beside a second Parquet (`naip-overviews.parquet`) that is not
  the mirror. The example gives the quarter-quad index
  `["collection-mirror", "metadata"]`, which is what makes role-first
  resolution possible at all.
- **`item_assets.image` and `renders.natural` are added.** The live collection
  has neither, so a tiler cannot learn that the pixels are under `image` or
  that they are plain RGB. The values are real: read from the mirror's
  `assets.image` struct, the asset is an RGB JPEG COG with roles
  `["data", "visual"]`.
- `summaries` is added with the five real slice values and the real `gsd`
  range (0.3–0.6 m).
- The national overview asset gains the `visual` role alongside `overview`,
  per the Portolan spec, and deliberately carries **no** `mosaic:slice`: it is
  a cross-slice composite, not the overview of any one year.
- The seven `support-*` provenance assets are elided for readability.

One honest wrinkle, which belongs to the catalog and not to this extension:
this collection publishes no item JSON at all, so the Parquet is not strictly a
*mirror* of items — it is the items. Portolan's `collection-mirror` role is
still the right place for it, and the extension's vocabulary is unaffected,
but a strict reading of "MUST exactly reproduce the collection's items" has
nothing to reproduce.

### [`ftw-series-collections.json`](examples/ftw-series-collections.json) + [`ftw-series-root-catalog.json`](examples/ftw-series-root-catalog.json) — collections as slices

Derived from
[`data.source.coop/ftw/global-data-2e/raster`](https://data.source.coop/ftw/global-data-2e/raster/catalog.json):
one Collection per year, 2017–2025, each wall-to-wall global on a UTM grid,
each with an exact `collection-mirror` asset and its own global `overview.tif`.
The best-formed catalog of the five surveyed, and the one that needs the least
from this extension.

On the member (2024):

```json
"mosaic:assets": ["data"],
"mosaic:series": "ftw-global-2e-raster",
"mosaic:slice": 2024,
"mosaic:slice_type": "integer",
"mosaic:overlap": false
```

On the root Catalog:

```json
"mosaic:series": "ftw-global-2e-raster",
"mosaic:slice_type": "integer",
"mosaic:assets": ["data"],
"mosaic:overlap": false,
"mosaic:default": { "slice": "latest" }
```

Worth looking at:

- **`mosaic:default` is on the root, not the member.** A single-year
  collection cannot say "latest" about anything; only the root sees the set.
  2025 is a complete slice here (14,590 COGs against 2024's 14,593), so
  `"latest"` is honest. Where a newest slice is partial, the root would pin an
  explicit value — `"slice": 2024` — which is why `slice` accepts a value and
  not just the keyword.
- **The asset-level `mosaic:slice`** is on `overview`, the year's global
  overview COG. Here it is redundant with the collection's own slice, and it
  is in the file to show the shape; it earns its keep on a flat collection
  that publishes several overview COGs under one collection.
- **`renders` is load-bearing and is added.** The item asset is a two-band
  `uint8` *probability* raster, not an image: drawn naively it is a grey
  smear. Two render entries select band 1 (field) and band 2 (boundary) with
  `bidx`, rescale 0–255 and apply `YlGn` and `magma`. Without this a client
  cannot usefully draw the collection at all, which is why FTW is the example
  where `renders` matters most.
- 3 of the 60 UTM-zone `child` links are kept for readability, with the
  elision noted in a fourth.

### [`s2-selection-only.json`](examples/s2-selection-only.json) — a predicate, and no server mosaic

Derived from
[`data.source.coop/tge-labs/s2-stac-geoparquet`](https://data.source.coop/tge-labs/s2-stac-geoparquet/sentinel-2-c1-l2a/collection.json):
31,531,697 Sentinel-2 Collection 1 L2A scenes.

```json
"mosaic:assets": ["visual"],
"mosaic:overlap": true,
"mosaic:default": {
  "filter": "eo:cloud_cover < 20 AND s2:nodata_pixel_percentage < 5",
  "filter-lang": "cql2-text",
  "sortby": [{ "field": "datetime", "direction": "desc" }]
}
```

Worth looking at:

- **No slice, no series, no mosaic.** This is the case the extension exists to
  describe *without* promising a tile server. 31.5 million overlapping scenes
  do not compose into a layer; the useful default is a query, evaluated by the
  client against its viewport, and this is all the metadata that takes. Both
  properties in the filter are real columns of the published table.
- **The year partitioning is not a slice.** `partition:keys` names `year`, and
  the example still declares no `mosaic:slice_property`, because a year of
  Sentinel-2 is not a layer anyone would draw. Physical partitioning and
  semantic slicing are different questions.
- **There is no `collection-mirror` asset, and the example does not invent
  one.** This collection's item table is 18 partitioned Parquet files reached
  through `partition:glob`; a single `collection-mirror` asset would be a
  fabrication. The extension therefore requires no mirror asset and defines no
  field naming one — it requires only that the properties in `filter` and
  `sortby` be columns of whatever the collection publishes as its item table.
  That turned out to be a real constraint discovered from real data, and it is
  in [Open questions](#open-questions).
- **No overview either.** The collection's only collection-level asset is a
  scene-density thumbnail, so a client has to fall back to drawing item
  footprints from the mirror at low zoom. Nothing in this extension papers
  over that.
- `item_assets` is trimmed from 23 keys to 6 and `table:columns` from 57 to 15,
  for readability, and 3 of the 12 `rel: "item"` year links are kept, with the
  elision noted in a fourth.

## What a JSON Schema cannot check

Schema conformance is necessary and not sufficient. A document can validate
here and still be unusable:

- **That the slice property exists.** `mosaic:slice_property` naming a
  property no item carries, or that is not a column of the item mirror,
  validates perfectly and yields zero slices.
- **That `filter` parses, and names real columns.** The schema checks that
  `filter` is a non-empty string. It does not parse CQL2, does not enforce the
  required subset, and cannot know the collection's columns.
- **That `sortby` fields are sortable, or present.**
- **That slice values agree with `mosaic:slice_type`.** The schema enforces
  this for a Collection's own `mosaic:slice` and for
  `mosaic:default.slice`. It does **not** enforce it for asset-level
  `mosaic:slice`, which would require reaching the root's `mosaic:slice_type`
  from inside `assets`; and it cannot enforce it at all for the *item property
  values* a `mosaic:slice_property` partitions on. A publisher declaring
  `integer` over a string column gets no complaint from any validator.
- **That members of a series agree**, or that a `mosaic:series` value resolves
  to anything. Cross-document consistency is out of reach of a per-document
  schema.
- **That `mosaic:overlap: false` is true of the items.** It is an assertion
  about geometry that only reading the footprints can confirm.

Checking these needs a conformance checker that reads the item mirror. That is
intended work in the Portolan tooling, not part of this repository.

## Validating this repository

`scripts/validate.py` is the whole test suite. It checks that
`json-schema/schema.json` and the served copy at `v0.1.0/schema.json` are
byte-identical, that the schema is valid JSON Schema draft-07, that every
example validates against it, and that 18 deliberately malformed documents are
**rejected** — so a passing run means the schema discriminates rather than
accepts everything. With `--stac` it additionally validates each example
against the STAC 1.1.0 core schema for its type, together with every other
extension the document declares (render, projection, raster, file, table,
scientific, version, partition, portolan).

```bash
pip install jsonschema pystac
python3 scripts/validate.py --stac
```

The extension's own identifier URL is excluded from the `--stac` pass until
GitHub Pages serves it.

## Open questions

Recorded rather than hidden. Each is a thing a reviewer may reasonably want
decided differently.

1. **Should `mosaic:slice_property` and `mosaic:slice` be allowed on the same
   Collection?** v0.1.0 forbids it, because one `mosaic:slice_type` cannot type
   two sets of values. The combination is meaningful — a collection that is
   the 2024 slice of a series and is internally sliced by month — and the fix
   is a second type field or a slice *object*. Neither is worth adding before a
   real catalog needs it, and `oneOf` now is cheaper to relax later than to
   tighten.

2. **Is `mosaic:slice_type` redundant with `table:columns`?** For a sliced
   collection, the mirror's schema already says `naip:year` is `int64`. The
   field is kept because it is also needed where there is no column to read
   (a series, where the slice value lives in `mosaic:slice`), and because a
   date-shaped *string* column cannot be distinguished from an opaque string
   column by type alone — which is exactly the case where ordering goes
   silently wrong. Reviewers who would rather infer it from `table:columns`
   have a real argument.

3. **Should the item table be required to be a `collection-mirror` asset?**
   Sentinel-2 says no: its table is 18 partitioned files reached through
   `partition:glob`, and demanding a single asset would have forced a
   fabricated example. So `filter`/`sortby`/`slice_property` are defined
   against "the collection's item table, however published". That is honest and
   it is vague, and the vagueness lands on implementers. A cleaner answer may
   be for Portolan to define a mirror role that a partitioned table can carry.

4. **`cql2-json` as a second `filter-lang`.** Excluded for now — one language,
   one parser. A machine-generated default selection (a catalog pipeline
   writing filters rather than a human) is the case that would justify it,
   and it would be additive: `filter-lang` exists precisely so this can change
   without breaking anything.

5. **Three-valued logic.** The required subset has one real divergence between
   SQL and client-side evaluation, under an explicit `NOT` over a nullable
   property. v0.1.0 handles it with a SHOULD on publishers
   (write `IS NOT NULL` explicitly) and a SHOULD on clients. A stricter
   answer is to forbid `NOT` over any property that can be null — unenforceable
   by a schema, and arguably the right MUST anyway.

6. **Does `mosaic:default` need a cardinality?** The selection rule yields one
   item per location. A scene-picking UI usually wants the top *n* candidates
   to offer the user. That is UI state, not catalog metadata, so no field —
   but a publisher who knows their archive might reasonably want to suggest a
   number.

7. **Per-slice overviews at scale.** Asset-level `mosaic:slice` covers a
   handful of overview COGs. NAIP's per-state-year overviews are *rows in a
   second Parquet file*, which no asset-level field reaches. Whether that
   pattern deserves vocabulary, or should simply be a second collection, is
   open.

8. **Should a series root be allowed to be a Collection?** It is allowed, and
   then `mosaic:series` without `mosaic:slice` is what distinguishes a root
   from a member. That is an implicit rule where the Catalog case has an
   explicit one. Forbidding Collection roots would be simpler and would
   exclude layouts that plausibly exist.

9. **Field name `mosaic:assets`.** It names *item* asset keys from a
   collection-level field, which reads oddly next to a Collection's own
   `assets`. `mosaic:item_assets` is more accurate and uglier; `mosaic:asset`
   (singular) loses the preference order. Named as the thing a render refers
   to, on the bet that matching render's `assets` vocabulary is worth the
   adjacency.

## Contributing

Open an issue. Design discussion for this draft lives in
[portolan-spec#326](https://github.com/portolan-sdi/portolan-spec/issues/326)
and the
[seamless raster plan](https://github.com/portolan-sdi/tiles.portolan-sdi.org/blob/main/docs/plans/seamless-raster.md).

All contributions are subject to the
[STAC Specification Code of Conduct](https://github.com/radiantearth/stac-spec/blob/master/CODE_OF_CONDUCT.md).
