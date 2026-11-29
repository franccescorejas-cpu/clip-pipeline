# EP010 "Anesthesia Doesn't Actually Put You to Sleep" — storyboard

Science (sources for the description):
- Propofol potentiates GABA-A receptors; binds the beta+/alpha- transmembrane interface. Structure: PDB 6X3T
  (human a1b2g2 GABA-A + GABA + propofol), Kim et al., Nature 585:303 (2020).
- GABA-A = chloride channel. Longer opening -> Cl- influx -> hyperpolarised, quiet neuron.
- Anesthesia vs sleep vs coma: Brown, Lydic & Schiff, NEJM 363:2638 (2010). No sleep-stage cycling, not arousable by surgical stimulus.
- Loss of cortical connectivity / communication under propofol: Lewis et al., PNAS 109:E3377 (2012).
Disclaimer: educational only, not medical advice.

Asset: `sim-studio/assets/pdb/GABAA.json` + `GABAA_surf.json` (chains A,C beta2; B,D alpha1; E gamma2; Fabs removed;
`pore_axis`, `propofol_sites`, `gaba_sites` precomputed).

| # | line | shot | cue words |
|---|------|------|-----------|
| 0 | hook | `hook`: particle brain, a dark wave sweeps over it, lights go out. Label ANESTHESIA ≠ SLEEP | doesn't, sleep |
| 1 | sleep busy | `sleep`: brain particles with blue travelling waves; sound ring hits, flash, AWAKE | busy, noise, wake |
| 2 | surgery | `surgery`: glass body, glowing scalpel line on abdomen, head stays dark. NO RESPONSE | cut, nothing |
| 3 | receptor | `receptor`: real GABA-A pentamer in a membrane, slow orbit. GABA-A RECEPTOR / PDB 6X3T | propofol, switch, GABA |
| 4 | normal | `normal`: top-down pore; GABA binds, pore opens briefly, few Cl- ions, closes. Meter blips | calm, split |
| 5 | propofol | `propofol`: propofol docks at the TMD site, pore held open, Cl- stream, NEURON ACTIVITY meter falls | wedges, chloride, quiet |
| 6 | network | `network`: brain regions linked by glowing lines; links fade out region by region | billions, talking |
| 7 | gap | `gap`: hypnogram overlay: sleep stages wave vs anesthesia flat gap; timeline with a hole | cycles, time, gap |
| 8 | end | `end`: dark brain, faint slow pulse; REVERSIBLE COMA / NOT SLEEP. Loops to hook | coma, sleep |

Voice notes: check "GABA" is said "GAB-uh" (fallback spelling "gabba"). "Propofol" = PRO-puh-fol.
