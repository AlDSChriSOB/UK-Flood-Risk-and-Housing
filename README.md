# England Surface-Water Flood Exposure and Area Property Values

**Decision:** use comparable district-level measures to decide where further research on housing and flood exposure is justified. This is not about learning the discount for individual homes.

Run `python run.py` offline with Python 3.10+ and open `index.html`. Search and sort districts or download the joined CSV. Install `requirements.txt` for `python run.py --refresh`; local source replay options are `--flood PATH --hpi PATH`.

## Methods and boundaries
- Environment Agency Risk of Flooding from Surface Water, November 2026, local authority sheet. Counts and shares use residential property-specific denominators from National Receptor Dataset 2023. Use the high annual probability class (at least 3.3%) as primary, and all three published bands as a sensitivity.
- HM Land Registry UK HPI district monthly average prices October 2025–September 2026; compare the September snapshot with the simple mean of the full twelve-month series. These area estimates are mix-adjusted but subject to revision. Averages represent areas, not address-level values.
- Exact name join after eleven explicit aliases and trim provider whitespace; no fuzzy matching, no imputation. North Gloucestershire corresponds to Tewkesbury E07000083 per the ONS renamed-and-revoked record. Missing counterparts are inventoried. City labels are not generalized to surrounding districts.
- Spearman rank correlation tests whether the two area-level measures move together descriptively; London exclusion and alternate measures are sensitivity checks, not a causal design. Don't use as a risk assessment of an address, price effect estimate, mortgage decision, or insurance premium proxy. A privacy-controlled geospatial transaction join and housing/location controls would be needed for a different research question.
- Contains Environment Agency and HM Land Registry data © Crown copyright/database right as applicable, used under the Open Government Licence; source URLs and exact asset hashes in `provenance.json`.

Test workflow: `python -m unittest -v`. Optional interaction verification: install Playwright and its Chromium engine, then run `python browser_test.py`.
