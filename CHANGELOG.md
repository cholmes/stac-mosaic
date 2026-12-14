# Changelog

All notable changes to this extension are documented here. The format follows
[Keep a Changelog](https://keepachangelog.com/en/1.0.0/), and this extension
adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

While the extension is **incubating**, a minor version bump may be breaking.
See the incubating notice in the [README](README.md).

## [Unreleased]

## [v0.1.0] - 2026-12-14

First draft, written for the Portolan
[seamless raster collections](https://github.com/portolan-sdi/tiles.portolan-sdi.org/blob/main/docs/plans/seamless-raster.md)
effort (decision D1) and drafted against five live catalogs before any
catalog PR.

### Added

- `mosaic:assets` — the item asset keys that may be mosaicked, in preference
  order. Required on a Collection.
- `mosaic:slice_property` — the item property whose distinct values partition
  a collection into slices.
- `mosaic:slice_type` — `integer`, `string`, `date` or `datetime`, fixing both
  the JSON type and the total order of slice values, and therefore what
  "latest" means.
- `mosaic:slice` — a Collection's own slice value within its series, or, on an
  asset, the slice that asset depicts.
- `mosaic:series` — the identifier shared by every collection of one series,
  and carried by the series root.
- `mosaic:overlap` — whether items within one slice redundantly cover the same
  location. Defaults to `true`.
- `mosaic:default` — the Default Selection Object: `slice`, `filter`,
  `filter-lang`, `sortby`. Defines the selection rule (first item in `sortby`
  order, among items of the selected slice satisfying `filter`, whose
  footprint contains the location) and the required CQL2-text subset, which is
  OGC *Basic CQL2* plus *Advanced Comparison Operators* restricted to
  property-against-literal comparisons.
- JSON Schema (draft-07) for the Collection, Catalog and Asset scopes, with
  the `mosaic:`-prefix exclusivity pattern so a misspelled field is rejected.
- Examples derived from live catalogs: NAIP (slice property),
  FTW 2024 + its series root (collections as slices), Sentinel-2 Collection 1
  L2A (selection predicate, no server mosaic).
- `scripts/validate.py`: schema-copy equality, draft-07 validity, example
  conformance, 18 negative cases, and optional STAC 1.1.0 core validation.

### Decided

- Series membership is expressed with **fields**, not a new link relation;
  the reasoning is in the README.
- The extension defines **no Item field**. A slice property is an ordinary
  item property in the publisher's own namespace.
- The extension defines **no field pointing at the item mirror**. The
  `collection-mirror` asset role and `partition:glob` already locate it.
- `cql2-json` is not an accepted `filter-lang` in this version.

[Unreleased]: https://github.com/cholmes/stac-mosaic/compare/v0.1.0...HEAD
[v0.1.0]: https://github.com/cholmes/stac-mosaic/releases/tag/v0.1.0
