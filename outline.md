# Monitoring Security Meshes with Time Domain Reflectometry

Dr.-Ing. Jan Sebastian Götte
ashen@jaseg.de
40C3, Hamburg, 2026-12-28

![](BMFTR_en_grau_gef_durch.eps)
![](PTF_Banner_Dunkel_EN.svg)
![](Logo NLnet Foundation.svg)
![](NGI0CommonsFund_tag_white_mono.svg)
![](tuda_logo_RGB.svg)
![](ashen-logo-text-dark-plain.svg)

<!--
Markdown format notes:

* bullet points are slide content

> "Quoted" text like this are my presenter's notes

![](image.jpg) are images that will be on the slide

Alt text is used for image captions

> [!NOTE]
> boxes are used to record image attribution

HTML comments like this one are omitted from output
-->

## Intro

### 30 Minutes

![](boak-crop.svg)

>  30 minutes is what David G. Boak from the US NSA said in 1981 the best secure enclosures could withstand a covert
>  attacker.
>  If the NSA can't do better, let's not kid ourselves - we won't either.
>  If we can't prevent access to a computer, we can at least penalize it.
>  The priority isn't intrusion prevention anymore, it's intrusion detection.

> [!NOTE]
> Source: David G. Boak, A History of U.S. Communications Security (The David G. Boak Lecture), Volume II, US NSA, 1981

<!-- ![](boak-title.svg) -->

### Physical Attacks

* Probe electrical signals or EM fields, inject glitches with probes or lasers 
* Hard to defend against
* New attacks all the time

![](teefail-interposer.jpg)
![](teefail-setup.jpg)

> [!NOTE]
> Image credit: tee.fail: Jalen Chuang, Alex Seto, Nicolas Berrios, Stephan van Schaik, Christina Garman and Daniel Genkin

### Security Meshes

* Security meshes cover a surface with a wire
* Detect cutting or drilling
* Approach almost as old as electronics
* Slew of patents in the 1870s
* Side note: Let's call these "Tamper Sensing Mesh" instead of "Security Mesh"

![](US112705-drawings-page-1.png)

> [!NOTE]
> Image: US Patent US112705, Inventor: William B. Guernsey

### Security Mesh Layouts

Covering a surface with a meandering conductor shows up in *1866*, and is still done today!
![](1866_patent_1.svg)

> [!NOTE]
> Image credit: GB Patent GB 1866 No 717, Inventor: Thomas Bewsher Moxon, from "Patents for Inventions. Abridgments of
> Specifications relating to Safes, Strong Rooms, Tills", British Patent Office, 1873, on archive.org via Google books:
> https://archive.org/details/patentsforinven21offigoog

### Tamper Response

* Electronic *tamper sensor* triggers automatic *tamper response*
    * Alarm bell
    * Calling the police
    * Erase secrets
    * Spread dye over paper contents
    * Energetic materials
> ![](pal-membrane.svg)
> [!NOTE]
> Image source: Ashton Carter et al., eds. Managing Nuclear Operations. Washington, D.C: Brookings Institution, 1987.
> 751 pp. ISBN: 978-0-8157-1313-5.

### Intrusion Attempts

* The tech changed, but the basic ideas didn't
* Sparkasse Gelsenkirchen might have wanted some of Guernsey's wires in late 2025

![](Tresorraum03.jpg)
![](screenshot-gelsenkirchen-dw.png)

> [!NOTE]
> Image credit: Polizeipräsidium Gelsenkirchen (permission granted on 2026-12-18)
> Image credit: Deutsche Welle, dw.com, 2026-01-13: https://www.dw.com/en/germany-gelsenkirchen-bank-thieves-used-manipulated-door/a-75489784

### Recent History

* Mesh manufacturing evolved
* Knit, woven, or hand-laid wires became printed circuits
* Sensing evolved with digital electronics
* Price: *430 k€* (mid-60s) to *1500 €* (early 80s), inflation adjusted

![](US3772674-drawings-page-3.png)

> [!NOTE]
> Image credit: US Patent US3772674A, Inventor: Albert M. Jackson, Martin Marietta Corp.

### Recent History

* HSMs only really use meshes at FIPS 140-2/3 Level 4!
* Most widespread use today: Card payment terminals
* Security IC meshes: No continuous power, no immediate response

![](photo-mesh-utimaco.jpg)

> [!NOTE]
> Image credit: Own work, utimaco FIPS 140-2 Level 4 HSM, circa 2011

### Sensing Approaches

* 1800s: galvanometers and Wheatstone bridges
* Today: comparators and pattern generators
* Still limited to continuity and resistance

![](US3610808-drawings-page-4.png)
![](utimaco-guts.jpg)

> [!NOTE]
> Image credit: US Patent US3610808, Inventor: Elwood R Horwinski, Lewis Engineering Co.
> Image credit: Own work, utimaco FIPS 140-2 Level 4 HSM, circa 2011

### Temperature Coefficient

* Resistance gives a *blurry* view of the mesh
* Limiting factor: Temperature stability
    * Copper tempco: 4000 ppm / K
    * 16 bit resolution: 15 ppm
    * 1 bit ~= 4 mK
    * 1 bit ~= 1 K over 3 x 3 mm inside 50 x 50 mm mesh

### The Limits of Resistance Monitoring

* Small holes are hard to detect
* Limit for making small holes: usually diameter:depth > 1:10
* 100 x 100 mm ^ 2 mesh, 150 µm traces: ~32 m of trace, ~110 Ω.
* 300 µm hole: +0.65 mΩ (6 ppm ~= 1.5 mK)
* Two layers, 200 µm hole: +1.1 mΩ (10 ppm, 2.5 mK)
* Undetectable by resistance alone!

![](single300_top.png)
![](double200_section.png)

### Time-Domain Sensing

* Solution: *time-domain sensing*
* Send an RF signal in, see reflections over time
* Resolves defects spatially
* Helps with temperature drift
* But how?

## Time-Domain Reflectometry

### Time-Domain Reflectometry

* TDR measures impedance along a trace
* Send a fast pulse in, record echoes from *the same end*
* Discontinuities cause partial reflections
* Arrival time ~= distance along trace

### Time-Domain Reflectometry

![](tdr-principle-lofi.svg)
> [!NOTE]
> Illustration of TDR. Branch: claude/tdr-animation

### Side Note: Equivalent-Time Sampling

* TDR signals are *fast*: nanoseconds per meter
* Directly digitizing: stupid fast ADC, chonky FPGA. Veeery expensive!
* Equivalent-Time Sampling: simple circuit, really cheap
* *One* snapshot measurement per pulse
* Move around measurement within pulse

### Equivalent-Time Sampling

> [!NOTE]
> Illustration of ETS. Branch:  claude/equivalent-time-sampling

### TDR Components

* We need:
    * Fast edges
    * A coupler
    * A sampler
    * Adjustable timing
* Let's build each one!

![](tdr-principle-lofi.svg)
> [!NOTE]
> Illustration of TDR. Branch: claude/tdr-animation

### Making Fast Edges

* We don't need pulses, an edge is enough
* We want edges below 1 ns (~= 7.5 cm)
* Modern CMOS outputs are *fast*: often sub-1 ns
* Use differential signals
* Plain FPGA IO pin: 200-300 ps ~= 2-3 cm resolution

### Generating Timing

* Send *stimulus* pulse, sample with *strobe*
* Strobe needs picosecond-adjustable delay
* Surprisingly easy to build: CMOS gate delay scales with VCC
* Even easier: Ready-made peripherals
    * STM32 F3/G4 HRTIM
    * Xilinx US+ ODELAY
    * Gowin GW1NZ ODELAY (?!!)

![](pulse_gen_discrete.svg)

### Fast Sampling

* RF Schottky diodes for cheap, fast sampling gate
* BAT15-04W: > 10 GHz for 0.35 €
* Logic makes fast edges, diode samplers need short pulses
* Solution: a *clip line*

![](tek-clip-line.svg)

> [!NOTE]
> Image source: Tektronix Circuit Concepts: Sampling Oscilloscope Circuits, part no. 062-1172-00, p. 77, Fig. 3-4, "3S1
> Gate Generators"

### Coupling Signals

* Stimulus into the mesh, echoes into the sampler
* Usually: Circulator or directional coupler
* Simpler: Splitter with three resistors
* We don't care if the sampler sees the stimulus

![](Wolfgang_der_Bastler-wm_commons_Koaxrichtkoppler.jpg)
> [!NOTE]
> Image credit: Wolfgang der Bastler on Wikimedia Commons, CC-BY-SA 3.0

### Signal Routing

* TDR signals are analog RF signals
* So are USB, HDMI, DisplayPort...
* Route TDR with high-speed digital parts!
* Measure mesh from both ends
* One TDR for several meshes

![](tdr_routing_dark.svg)

### Putting It All Together

* Proof of concept
* Left: Specimen, four mesh pitches
* Right: Measurement board
    * STM32G474 for timing
    * Pulse amps: HDMI redrivers, 74LVC, etc.
    * Discrete 74LVC delay generator
    * USB 3 switches for termination and reversing

![](pic_board_setup_2_small.jpg)

### Experiment Results

![Short / open / matched termination (-1/+1/±0)](full_plot_term.svg)
![A few mm of mesh bridged by a wire](fig_drill_mod_shape_new.svg)

### Automatic Detection

* How do we detect attacks?
* Traces from both ends, several terminations
* Cross-compare traces (details in paper)
    * 1 (top left): intact vs. intact
    * 4 (bottom right): attack vs. attack
    * 2/3 (top right/bottom left): intact vs. attack

![](plot-corr-example.png)

> [!NOTE]
> Paper: https://tches.iacr.org/index.php/TCHES/article/view/12692

### Results: Broken or Shorted Traces

* Simple attacks: Broken and shorted traces

![Broken trace](plot-corr-interrupt.png)
![Shorted traces](plot-corr-short.png)

### Results: Detecting the Tools

![Soldering iron touching](plot-corr-iron.png)
![Scope probe touching](plot-corr-probe.png)
![30 mm wire soldered on](plot-corr-wire.png)

### Results: Making Room

* Let's say you make room for a hole
* Minimal patch
    * Before: intact
    * After: 0.5 mm cut, 3 mm wire patch
* ...if you can even get there!

![](plot-corr-patch.png)
![](pic_manip_microsoldering_new_small.jpg)

### Results: Distinguishing Copies

* Oops, we've made a *PUF*
* We can distinguish identical copies
* (Likely) Cause: FR-4 fiber weave alignment

![](plot-corr-puf.png)

## Make Your Own

### The ashen Project

* *ashen* software and *Yanartas* HSM hardware
* ashen: firmware and Linux support for mesh monitoring and fast RAM wiping
* Funded by Prototype Fund (ashen) and nlnet (Yanartas)
* Use them as a base for your own designs

<!-- FIXME nlnet and ptf logos -->

### Designing Meshes

You can design your own mesh. Decide:
* Process and material
* 3D shape and size
* Structure size and electrical layout
* Trace layout approach
* Don't forget cabling to the outside!

![](photo-mesh-1.jpg)
![](photo-mesh-2.jpg)
![](photo-mesh-3.jpg)
![](photo-mesh-4.jpg)

### Dealing with Corners

* Tolerances keep meshes from reaching the board edge
* How do you cover a 3D shape?
    * Bend around corners
    * Overlap meshes
    * Easy with FPC, harder with PCB
* Shout-out: Inertial HSM for rigid PCBs
    <!-- FIXME add small QR here linking to IHSM URL -->

![](mesh-wrap-annotated.svg)

> [!NOTE]
> Inertial HSM: https://tches.iacr.org/index.php/TCHES/article/view/9290

### Yanartas Pillowbox Generator

* *yanartas-pillowbox* edge-protected enclosure from a single FPC
* Or two smaller identical FPCs, to save cost
* Design tool included (slopcoded, beware!)
* Or draw your own. Just make paper mockups!

![](pillowbox.jpg)

<!-- FIXME add small QR here linking to yanartas, URL in note -->

> [!NOTE]
> Yanartas homepage: https://ashen.yasec.de/yanartas/

### Isotropic Meshes with YPG

* Orthogonal layouts don't reach edges well
* Simulated annealing fits cells to outlines
* Keeps traces off fold lines
* Based on Bedel, Coudert-Osmont, Martínez, Nishat, Whitesides, et al.
* Built into yanartas-pillowbox

![](pillowbox-mesh.jpg)

> [!NOTE]
> Paper reference: Adrien Bedel, Yoann Coudert-Osmont, Jonàs Martínez, Rahnuma Islam Nishat, Sue Whitesides, and Sylvain
> Lefebvre. Closed space-filling curves with controlled orientation for 3D printing. Computer Graphics Forum, In press.
> DOI: 10.1111/cgf.14488. URL: https://inria.hal.science/hal-03185200/file/ClosedSpaceFillingCurve.pdf

### Yanartas Warp Monitoring

* *Yanartas Warp*: proof-of-concept monitor
* Sampling TDR approach
* Many more outputs via deep switch matrix
* Fast: cheap FPGA and two parallel samplers
* Open source, available today
* Next up: *Yanartas Weft* environmental tamper sensor
* Crowdfunding spring 2027

![](board_warp.jpg)

<!-- FIXME place QR code to warp homepage here (URL in note)

> [!NOTE]
> Yanartas warp: https://git.yasec.de/yasec/yanartas-warp

<!-- FIXME nlnet funded by logo here -->

### Conclusion

* 1870s: 200 000 € for a bank vault with mesh walls
* 1980s: 1500 € estimated for a membrane
* 2000s: 20 000 € for ready-made rackmount HSMs
* Now: 150 € to build your own security mesh

### Questions?

* Crowdfunding spring 2027
* Ideas, applications, hardware? *Let's collaborate!*
* ashen@jaseg.de

![](BMFTR_en_grau_gef_durch.eps)
![](PTF_Banner_Dunkel_EN.svg)
![](Logo NLnet Foundation.svg)
![](NGI0CommonsFund_tag_white_mono.svg)
![](tuda_logo_RGB.svg)
![](ashen-logo-text-dark-plain.svg)

