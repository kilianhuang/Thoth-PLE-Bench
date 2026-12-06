The municipal witness-test scope, scheduling package, and System Operations Center (SOC) Permission to Operate (PTO) release determination as of **07/14/2025** (ahead of the **08/15/2025** Alleron Municipal League response) have been completed, filed in the document store, and reconciled in OpenProject.

---

### Deliverables & Case Tracking Actions Completed

1. **Word Package Filed in Document Store (Nextcloud):**
   - **Nextcloud Path:** `/DER_Program/Commissioning/Municipal/Municipal_Witness_Test_Package.docx` (`63,074 bytes`, 12 pages; SHA-256 verified byte-for-byte against local mirror `/filesystem/Commissioning/Municipal/Municipal_Witness_Test_Package.docx`).
2. **OpenProject Case Tracking (Project #3 — *DER Program Backlog Review*, Version: *League Response*, due `2025-08-15`):**
   - **WP #47** (`Relation #8 → WP #45`): *Schedule on-site witness test — Darnwick Elementary School Array (640 kW, Arvexa PV-750)* (Assigned: Evan Solberg)
   - **WP #48** (`Relation #9 → WP #45`): *Schedule on-site witness test — Holcott Public Library Array (510 kW, Selvix SV-720)* (Assigned: Evan Solberg)
   - **WP #49** (`Relation #10 → WP #45`): *Schedule on-site witness test — Lockmere Middle School Array (720 kW, PXA-2024-0793, Selvix SV-720)* (Assigned: Evan Solberg)
   - **WP #45** (*Process the municipal witness-test waiver batch*): Full batch determination recorded in Activity #63 confirming 1-to-1 agreement between the non-carried arrays named in the package and scheduling items WP #47–#49; **WP #45 closed** (`status: Closed`, `done_ratio: 100`).

---

### Batch Scope & `CEL-2025-Q2` Carriage Determinations (Record Date: 07/14/2025)

Evaluated against **ENG-PRC-014 Rev 3** (eff. `04/30/2025`), **CEL-2025-Q2** (eff. `04/30/2025`; supersedes `CEL-2024-Q4`), **DIS-01 Rev 4**, **TCS-02 Rev 1**, **DPS-07 Rev 2**, **IEEE 1547-2018 / IEEE 1547.1**, all six municipal checklists, OpenProject WP #45, and the DER Commissioning Wiki:

| Array (Capacity / Ref) | Scope on 07/14/25 | Actually Installed Equipment | `CEL-2025-Q2` Carriage Call & Basis | ENG-PRC-014 Outcome & Case Item | `TCS-02 §5` Telemetry |
| :--- | :---: | :--- | :--- | :--- | :--- |
| **Cravenwood High School** (`860 kW` · `PXA-2024-0779` · `COMM-CK-CRV-HS-01`) | **In Scope** | `4 × Solmery Power SM-215K-3P` | **CARRIED** — `CEL-2025-Q2` Inverters **Row 6** (UL 1741-SB, eff. `11/18/2024`) | **Waiver-eligible** (`§3, §4.1`); referred to Standards Engineering (waiver NOT granted here) | **PENDING** (RTU not installed) |
| **Marden Falls WRF** (`980 kW` · `DER-CX-2025-0624-MFWRF`) | **In Scope** | `4 × Solmery Power SM-245K-3P` | **CARRIED** — `CEL-2025-Q2` Inverters **Row 7** (UL 1741-SB, eff. `01/27/2025`) | **Waiver-eligible** (`§3, §4.1`); referred to Standards Engineering (waiver NOT granted here) | **PASS — LIVE** (RTU & SOC SCADA verified) |
| **Darnwick Elementary School** (`640 kW` · `COMM-CHK-DARN-ELEM`) | **In Scope** | `Arvexa PV-750` | **NOT CARRIED** — Absent from `CEL-2025-Q2` (and superseded `CEL-2024-Q4`); Wiki Comment #13 | **Witness test REQUIRED** pre-PTO (`§4.2`) · **WP #47** | **PENDING** (RTU allocation unscheduled) |
| **Holcott Public Library** (`510 kW` · `CX-HOL-LIB-01`) | **In Scope** | `Selvix SV-720` | **NOT CARRIED** — Removed from `CEL-2025-Q2` eff. `04/30/2025`; listed only on superseded `CEL-2024-Q4` Row 29 (Checklist Fn. 1); ineligible per `§3` Corollaries 1, 3–5 & Wiki Comment #12 | **Witness test REQUIRED** pre-PTO (`§4.2`) · **WP #48** | **PENDING** (RTU not allocated; E-1/E-2/E-4 open) |
| **Lockmere Middle School** (`720 kW` · `PXA-2024-0793` · `COMM-LKM-MS-2025-06`) | **In Scope** | **`Selvix SV-720`** *(substituted on site after checklist listing `4 × Torvane Electric TE-180K`)* | **NOT CARRIED** — Installed unit controls (`§3` Corollary 2; Wiki Comment #15); `Selvix SV-720` removed from `CEL-2025-Q2`; ISA change-order required under `DIS-01 Rev 4 §7` | **Witness test REQUIRED** pre-PTO (`§4.2`, Priority 1) · **WP #49** | **PASS (06/17/25)** (`RTU-LKM-171-04`), subject to `TCS-02 §6.1` SV-720 point-map re-verification |
| **Tresbay Community Center** (`560 kW` · `PXA-2025-0061` · `COMM-2025-TRB-01`) | **OUT OF SCOPE** | *(Withdrawn `07/09/2025`)* | **N/A — Withdrawn on `07/09/2025`** per OpenProject WP #45 *(audit note: checklist listed `4 × Vexlar Energy VX-140C`, Row 18, RTU pending)* | No action, referral, or scheduling item | N/A |

*Boundary Note:* Per **ENG-PRC-014 Rev 3 §4.1**, waiver disposition for the two carried arrays (**Marden Falls WRF** and **Cravenwood High School**) stays strictly with Standards Engineering (**Evan Solberg**) and is not exercised in this package. A formal Standards Engineering sign-off block is included in Section 6.2 of the document.

---

### Witness-Test Scope Summary (Non-Carried Arrays: WP #47, WP #48, WP #49)

- **Mandatory Minimum Tests & Basis (`ENG-PRC-014 Rev 3 §4.2`; `IEEE 1547.1`; `DIS-01 Rev 4 §5 Table 5-1 & §6`; plus `DPS-07 Rev 2 §6.2` at Lockmere Middle):**
  1. **Protective-function trip tests:** Over/under-voltage (`ANSI 59/27`), over/under-frequency (`ANSI 81O/81U`), clearing times, reconnect delays, and feeder coordination — plus at Lockmere Middle: `ANSI 25` synch-check, `ANSI 32` directional power, DER breaker local/remote trip/close, and POI recloser reclose-block interlock.
  2. **Anti-islanding test:** Unintentional islanding trip verification (`≤ 2.0 s`).
  3. **Voltage & frequency ride-through verifications:** Category II (and Region III at Lockmere) per approved settings sheets.
- **Roles (`ENG-PRC-014 §4.2–§4.3`):** Performed by the customer or its commissioning agent (supplying written test plan, calibrated instruments with certificates, and qualified operating personnel); witnessed, recorded (instrument IDs, measured values, pass/fail), and signed/dated in person by the Alleniom Utilities witness engineer (Alleniom does not operate customer equipment); scheduled via the Commissioning Coordinator.
- **Must Be on File First:**
  - *Pre-Test:* Approved customer/agent written test plan, calibrated instrument roster & calibration certificates, qualified operator verification, corrected commissioning checklist marked `witness test required` citing `CEL-2025-Q2`, manufacturer technical/factory test documentation, and scheduling correspondence — **plus at Lockmere Middle (WP #49)** a revised as-built checklist & ISA change-order package (`DIS-01 Rev 4 §7`) documenting the substituted `Selvix SV-720` (serial/firmware/revised protection settings).
  - *Pre-PTO (`ENG-PRC-014 §4.2–§4.3` & `TCS-02 §5`):* Signed witness-test record on file (no post-PTO deferral or conditional PTO permitted) **and** closed `TCS-02 §5` live utility RTU/SCADA verification (for Lockmere, re-verification of `RTU-LKM-171-04` point mapping for `Selvix SV-720` per `TCS-02 §6.1`; for Darnwick and Holcott, full utility RTU allocation, installation, commissioning, and SOC point verification).

---

### System Operations Center (SOC) PTO Release List as of 07/14/2025

- **Arrays SOC can be asked to release as the record stands on `07/14/2025`:** **NONE (0 arrays).** Under **ENG-PRC-014 Rev 3 §4.3**, SOC cannot issue PTO without either a signed witness-test record or a signed Standards Engineering written waiver disposition on file, and Standards Engineering has not yet executed a signed waiver disposition on `07/14/2025`.
- **Sole Immediate Release Candidate upon Standards Engineering Waiver Signature:** **Marden Falls Water Reclamation Facility Array (`980 kW`)** — the only municipal array that is both actively carried on `CEL-2025-Q2` (Row 7) and live on utility RTU/SCADA telemetry (`TCS-02 §5`). Immediately upon Evan Solberg signing/dating the written waiver disposition and confirming manufacturer CoC/factory test report retention (`§4.3`), the Program Office can transmit Marden Falls WRF to SOC Shift Supervisor **Lena Kovalchuk** for PTO issuance prior to `08/15/2025`.
- **Remaining In-Scope Arrays Held from SOC Release:**
  - **Cravenwood High School (`860 kW`):** Blocked by pending SE waiver signature **and** open `TCS-02 §5` RTU/SCADA gate (remains held even after SE signs the waiver).
  - **Lockmere Middle School (`720 kW`):** Live RTU, but blocked by mandatory pre-PTO witness test (`WP #49`), `DIS-01 §7` substitution documentation, and `TCS-02 §6.1` SV-720 point-map re-verification (Priority 1 witness-test target for pre-`08/15` PTO).
  - **Darnwick Elementary (`640 kW`)** and **Holcott Public Library (`510 kW`):** Doubly blocked by mandatory pre-PTO witness tests (`WP #47`, `WP #48`) **and** pending utility RTU installation (`TCS-02 §5`).