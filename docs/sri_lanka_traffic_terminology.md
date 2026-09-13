# Sri Lankan Traffic Terminology Research

Status: research reference for future application integration. This document is
not a legal classification or a source of current fine amounts.

## Why This Is Separate From the POC Catalogue

The POC uses cause labels from the RTA dataset. Those labels describe recorded
accident causes and are not Sri Lankan legal offence codes. The future
application should maintain a separate jurisdiction-specific catalogue whose
terms, offence references, and effective dates are verified against current Sri
Lankan law and gazetted schedules.

## Concepts Found In The Research

Searches of Sri Lankan legal and government sources consistently surfaced
terminology including speeding or high-speed driving, reckless driving,
overtaking from the left, driving under the influence, red-light violations,
and vehicle or driver compliance offences. These terms are useful candidates
for a future Sri Lankan catalogue, but they must not be treated as direct
translations of the RTA labels.

| RTA source label | POC interpretation | Possible Sri Lankan concept | Mapping status |
| --- | --- | --- | --- |
| Driving at high speed | `speeding` | Speeding or high-speed driving | Candidate concept; verify thresholds and offence wording |
| Overspeed | `speeding` | Speeding or high-speed driving | Candidate concept; verify thresholds and offence wording |
| Driving carelessly | `driver_behaviour` | Careless or reckless driving | Similar concept only; do not assume legal equivalence |
| Overtaking | `overtaking_manoeuvre` | Overtaking, including possible left-side overtaking | Context required; the direction and road situation matter |
| Drunk driving | `impaired_driving` | Driving under the influence of alcohol | Candidate concept; verify the current legal terminology |
| Driving under the influence of drugs | `impaired_driving` | Driving under the influence of drugs | Candidate concept; verify evidence and legal terminology |
| Overloading | `vehicle_load` | Overloaded vehicle or load-limit offence | Candidate concept; verify vehicle class and limit |
| Improper parking | `parking` | Parking or obstruction offence | Context required; verify the applicable restriction |
| No priority to vehicle | `right_of_way` | Right-of-way violation | Context required; identify the road rule involved |
| No priority to pedestrian | `right_of_way` | Failure to give way to a pedestrian | Context required; verify the applicable crossing or road rule |
| No distancing | `following_distance` | Unsafe following distance | Similar safety concept; may not be a standalone offence label |
| Changing lane to the left/right | `lane_change` | Unsafe or prohibited lane change | Context required; direction alone is not enough |
| Moving Backward | `reversing_manoeuvre` | Unsafe reversing | Context required; not a direct offence name |
| Driving to the left | `lane_position` | Road-position or lane-use issue | Ambiguous; driving on the left is normal in Sri Lanka |
| Getting off the vehicle improperly | `passenger_behaviour` | Passenger-safety issue | Not necessarily a traffic offence |
| Overturning / Turnover | `outcome_like` | Loss-of-control outcome | Not a specific violation; retain only as an accident-cause feature |
| Other / Unknown | `other_or_unknown` | No reliable legal mapping | Keep as unknown or ambiguous |

## Source Trail

The terminology review used the following source types and search results:

- **Motor Traffic - Consolidated (2024)**, Lanka Law, a consolidated copy of
  Sri Lankan motor-traffic legislation. Search result domain:
  `lankalaw.net`.
- **Motor Traffic (Amendment) Act, No. 8 of 2009**, Department of Motor
  Traffic, official government source. Search result domain: `dmt.gov.lk`.
- **Revision of the fines imposed on traffic offences committed under the Motor
  Traffic Act**, Cabinet Office of Sri Lanka, official government source.
  Search result domain: `cabinetoffice.gov.lk`.
- **Department of Motor Traffic**, official government department information.
  Search result domain: `transport.gov.lk`.

Current fines, thresholds, offence names, and legal mappings must be checked
against the latest official Act, regulations, Gazette, or government guidance
before real Sri Lankan API integrations are added.

## Design Rules For The Main Application

1. Keep source-dataset cause labels separate from legal offence labels.
2. Give each jurisdiction-specific offence a stable code, display name, legal
   reference, effective date, and source URL.
3. Store the jurisdiction and source version with every mapping.
4. Represent uncertain mappings explicitly instead of silently mapping them.
5. Never present an accident cause prediction as a finding that a person
   committed a legal violation.
