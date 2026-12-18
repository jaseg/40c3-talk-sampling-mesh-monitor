# Monitoring Security Meshes with Time Domain Reflectometry

## Intro

### 30 Minutes

![](boak-crop.svg)

### 30 Minutes

* 30 minutes is what David G. Boak from the US NSA said in 1981 the best secure enclosures could withstand a covert
  attacker.
* If the NSA can't do better, let's not kid ourselves - we won't either.
* If we can't prevent access to a computer, we can at least penalize it.
* The priority isn't intrusion prevention anymore, it's intrusion detection.

![](boak-title.svg)

### Physical Attacks

* Physical attacks can try to probe electrical signals, probe EM fields, inject glitches using electrical probes or
  lasers 
* Physical attacks are hard to defend against
* New attacks being shown all the time

![](teefail-interposer.jpg)
![](teefail-setup.jpg)
> [!NOTE]
> Image credit: tee.fail: Jalen Chuang, Alex Seto, Nicolas Berrios, Stephan van Schaik, Christina Garman and Daniel Genkin

### Physical Access

* Attacker needs electrical contact (electrical), physical proximity (EM), or a line of sight (optical)
* Probes can be thin needles that fit through small holes
* Size limited by probe rigidity and hole aspect ratio
* You can drill a 50 µm hole, just not very deep. Usually, max dia/depth 1:10

### Intrusion detection and tamper response

* To discourage physical attacks, we're looking for electronic tamper sensors.
* Tamper sensor triggers tamper response
    * alarm bell
    * calling the police
    * secrets erased
    * dye spread over paper contents
    * energetic materials
> ![from: Ashton Carter et al., eds. Managing Nuclear Operations. Washington, D.C: Brookings Institution, 1987. 751 pp.
ISBN: 978-0-8157-1313-5.](pal-membrane.svg)

### Tamper sensor designs
* Tamper sensors, it turns out, are almost as old as electronics itself.
> [!NOTE]
> US Patent US112705, Inventor: William B. Guernsey
![](US112705-drawings-page-1.png)
* There are many patents, going back to the 19th century, for bank vaults with wires in their walls that break when
  someone uses a pickaxe on them

### Tamper sensor history

An 1866 patent already introduces the meandering trace layout used in today's security meshes
![](1866_patent_1.svg)

> [!NOTE]
> Image credit: GB Patent GB 1866 No 717, Inventor: Thomas Bewsher Moxon, from "Patents for Inventions. Abridgments of
> Specifications relating to Safes, Strong Rooms, Tills", British Patent Office, 1873, on archive.org via Google books:
> https://archive.org/details/patentsforinven21offigoog

### Intrusion attempts

* Since the 19th century, this tech has changed, but some fundamental ideas have stayed the same since the invention of
  electricity
* Here's an example from a year ago where someone might have needed one of Guernsey's wires.

![](Tresorraum03.jpg)
![](screenshot-gelsenkirchen-dw.png)

> [!NOTE]
> Image credit: Polizeipräsidium Gelsenkirchen (permission granted on 2026-12-18)
> Image credit: Deutsche Welle, dw.com, 2026-01-13

### Recent History

* Mesh manufacturing evolved
* Knit, woven, or hand-laid wire meshes became printed circuits
* Sensing evolved with the proliferation of digital electronics

![](US3772674-drawings-page-3.png)

> [!NOTE]
> Image credit: US Patent US3772674A, Inventor: Albert M. Jackson, Lockheed Martin Corp.

* Callback to Boak: Boak stated the NSA knew of mesh foils since mid-60s
* Price came down from 430 k€ (mid-60s) to 1500 € (early 80s, both inflation adjusted)

### Recent History

* HSMs are often said to use meshes, but they only really do at FIPS-140-\[23] Level 4!
* Today, payment terminals are the single most widespread application
* Some security ICs have meshes, but no continuous power supply and so no active tamper response at the time of an
  attack

![](photo-mesh-utimaco.jpg)

> [!NOTE]
> Image credit: Own work, utimaco FIPS 140-2 Level 4 HSM, circa 2011

### Sensing Approaches

* In the 1800s, we started with galvanometers and Wheatstone bridges
* Galvanometers have become comparators, but overall we're still just sensing continuity and maybe resistance

![](US3610808-drawings-page-4.png)
![](utimaco-guts.jpg)

> [!NOTE]
> Image credit: US Patent US3610808, Inventor: Elwood R Horwinski, Lewis Engineering Co.
> Image credit: Own work, utimaco FIPS 140-2 Level 4 HSM, circa 2011

### Temperature Coefficient

* Sensing resistance only provides a *blurry* view of mesh state
* Temperature stability is the limiting factor
    * Resistance increases by 3990 ppm / K when heating the whole mesh
    * 10 ppm / K when heating a 5 x 5 mm area

### The Limits of Resistance Monitoring

* A mesh of 100 x 100 mm ^ 2 using 150 µm traces has ~32 m of trace, at 1oz Cu that's ~110 Ω.
* Drilling a 300 µm hole here causes only a 0.65 mΩ change (6 ppm!)
    * That's the same as a 1.5 mK temperature change
    * Impossible to detect
* Even using two layers, a 200 µm hole only adds ~1.1 mΩ (10 ppm, 2.5 mK)

![](single300_top.png)
![](double200_section.png)

### Time-Domain Sensing

* The solution to limited resistance resolution is to use time-domain sensing
* Idea: Send RF signal into the mesh, get information about its impedance across time
* Can resolve defects spatially
* Also helps with temperature drift
* But how?

## Time-Domain Reflectometry

### Time-Domain Reflectometry

* Time-Domain Reflectometry (TDR) measures impedance along a trace's length
* Very fast pulse sent into trace, echoes coming out *the same end* recorded over time
* Partial reflections at impedance discontinuities
* Arrival time of the reflection at the start indicates distance along trace

### Time-Domain Reflectometry

![](tdr-principle-lofi.svg)
> [!NOTE]
> Illustration of TDR. Branch: claude/tdr-animation

### Side note: Equivalent-Time Sampling

* Key observation: TDR signals are *fast* (nanoseconds per meter)
* Directly digitizing needs a stupid fast ADC and chonky FPGA. Veeeery expensive!
* Thus, we use Equivalent-Time Sampling
* Only take *one* measurement for every stimulus
* Change when you take that one measurement

### Equivalent-Time Sampling

> [!NOTE]
> Illustration of ETS. Branch:  claude/equivalent-time-sampling

### How to Build a TDR

* Recap: To build a TDR, we need:
    * Fast edge gen
    * Coupler
    * Sampler
    * Adjustable phase timing generator
* Let's explore these components!

![](tdr-principle-lofi.svg)
> [!NOTE]
> Illustration of TDR. Branch: claude/tdr-animation

### Making fast edges

* We don't need pulses, an edge is enough
* In a mesh, 1 ns corresponds to ~7.5 cm of trace
    * Thus, we want edges sub-1 ns
* Modern digital circuits are *fast*
* Simple low-voltage CMOS outputs are often sub-1 ns risetime
* We tested a few options, and a straight FPGA IO pin was in the 200-300 ps range, so 2-3 cm spatial resolution

### Generating Timing

* A TDR sends *stimulus*, then samples with *strobe*
* Strobe needs picosecond-scale adjustable delay
* Surprisingly easy to build: Delay of logic gates is proportional to supply voltage
    * We tried this, it works
* Easier way: Ready-made peripheral
    * STM32 F3/G4 HRTIM (not: H5/H7 HRTIM!)
    * Xilinx US+ ODELAY
    * Gowin GW1NZ ODELAY (?!!)

![](pulse_gen_discrete.svg)

### Coupling Signals

* We need to couple the stimulus into the mesh
* We need to couple echoes from the mesh into the sampler
* Conventional: Circulator or directional coupler
* We don't care if the sampler sees the stimulus
* Three resistors do the job. Lossy, but who cares, just make the stimulus LOUDER

![](Wolfgang_der_Bastler-wm_commons_Koaxrichtkoppler.jpg)
> [!NOTE]
> Image credit: Wolfgang der Bastler on Wikimedia Commons, CC-BY-SA 3.0

### Signal Routing

* TDR signals are high-speed analog RF signals
* But so are high-speed "digital" signals such as USB, HDMI, DisplayPort etc.
* We can route TDR signals using parts meant for high-speed digital signals!
* Measure mesh from both ends
* Measure several meshes using a single TDR

![](tdr_routing_dark.svg)

### Fast Sampling: Making Pulses from Edges

* Stimulus needs an edge, but sampling needs a pulse
* Even slow logic makes fast edges these days, but not short pulses
* Solution: Clip Line

![Tektronix Circuit Concepts: Sampling Oscilloscope Circuits, part no. 062-1172-00, p. 77, Fig. 3-4, "3S1 Gate Generators"](tek-clip-line.svg)

### Fast Sampling Gates

* With a fast pulse, all you need to sample is a fast diode
* RF Schottkies are cheap and plenty fast
* BAT15-04W for instance goes past 10 GHz for 0.35 €

### Putting it all together

* Here's the version alpha proof of concept
* Left: Test specimen with four different pitch meshes
* Right: Measurement board
    * STM32G474 for timing
    * Multiple pulse amplifier options (HDMI redrivers, 74LVC)
    * Discrete 74LVC Delay Gen
    * Adjustable termination and mesh start/end flipping through USB 3 switch ICs

![](pic_board_setup_2_small.jpg)

### Experiment Results

* Here's what a trace looks like.
* Left: short/open/matched termination (reflection -1/+1/±0)
* Right: Detail when a few mm of mesh are bridged with a short wire

![](full_plot_term.svg)
![](fig_drill_mod_shape_new.svg)

### Automatic Detection

* How do we detect attacks?
* Take traces from both ends, with different terminations
* Compare traces to each other (details in paper)
    * 1 top left: intact vs. intact
    * 4 bottom right: attack vs. attack (doesn't mean much)
    * 2/3 top right/bottom left: intact vs. attack

![](plot-corr-example.png)

> [!NOTE]
> Paper URL: https://tches.iacr.org/index.php/TCHES/article/view/12692

### Results: Broken or Shorted Traces

* Simple attacks: Broken and shorted traces
* Left: broken
* Right: shorted

![](plot-corr-interrupt.png)
![](plot-corr-short.png)

### Results: Detecting the Tools

* Advanced attacks
    * Soldering iron touching
    * Oscilloscope probe touching (100 MHz x10)
    * 30 mm wire soldered down

![](plot-corr-iron.png)
![](plot-corr-probe.png)
![](plot-corr-wire.png)

### Results: Minimal Patches

* Remember the 300 µm hole?
    * One way to make space for holes is to move a trace out of the way
* Minimal patch
    * Before: intact
    * After: 0.5 mm break with 3 mm wire patch
    * ...and that assumes you can even get there in the first place!

![](plot-corr-patch.png)
![](pic_manip_microsoldering_new_small.jpg)

### Results: Distinguishing Copies

* Oops, we've made a PUF
* We can distinguish identical copies
* FR-4 PCB substrate glass fiber weave alignment

![](plot-corr-puf.png)

## Make Your Own

### The ashen Project

* In the ashen project, I have built firmware and Linux support for mesh monitoring and fast RAM deletion
* Part of that is the Yanartas HSM hardware platform
* Funded by Prototype Fund (software) and nlnet (hardware)
* You can use ashen firmware and kernel drivers, and Yanartas hardware as a base for your own designs

### Make Your Own!

* What you'll need:
    * A mesh
    * A monitoring circuit
    * A continuous power supply
    * A chonky microcontroller

### Designing meshes

* You can design your own mesh.
* First, decide manufacturing process and material
* Then 3D shape and size needed
* Then structure size and electrical layout
* Then mesh trace layout approach
* Don't forget to account for cabling to the outside world!

![](photo-mesh-1.jpg)
![](photo-mesh-2.jpg)
![](photo-mesh-3.jpg)
![](photo-mesh-4.jpg)

### Dealing with Corners and Edges

* Even with perfect alignment, manufacturing tolerances mean you can't put the mesh right up to the board edge
* Then, how do you build a mesh to cover a 3D shape?
* Two ways: Avoid corners (i.e. bend), or overlap meshes at corners
* Easy with FPC, harder with PCB
* shout-out inertial HSM approach for rigid PCBs

![](mesh-wrap-annotated.svg)

### Yanartas Pillowbox Generator

* yanartas-pillowbox is a design for an edge-protected mesh enclosure made from a single FPC
* There's an option to use two identical, smaller FPCs instead of one large one to save cost
* There's a (slopcoded, beware!) design tool
* Or you can draw your own, it's not that difficult. Just make paper mockups!

![](pillowbox.jpg)

### Isotropic Meshes with YPG

* Observation: conventional orthogonal layouts don't reach edges very well
* Solution: Use simulated annealing to make mesh cells conform to outlines better
* Based on https://inria.hal.science/hal-03185200/file/ClosedSpaceFillingCurve.pdf
* Integrated into yanartas-pillowbox tool
* Keeps mesh from crossing fold lines

![](pillowbox-mesh.jpg)

### Yanartas Warp Monitoring

* Yanartas Warp is a PoC monitoring circuit
* Sampling TDR approach
* Many more outputs using deep switching matrix
* Higher sample rate using cheap FPGA and two parallel samplers
* Open source, available today

![](board_warp.jpg)

### Conclusion

* In the 1870s, you could get a bank vault with mesh walls (200 000 €) 
* In the 1980s, the NSA had a 1500 € mesh membrane
* Since 2000, large corporations can buy ready-built rackmount HSMs for > 20 000 €
* Now, you can build your own mesh for 150 € including monitoring

### Outlook

* Have a look at ashen for secure monitoring firmware
* Yanartas Hardware WIP:
    * Weft environmental sensor
    * rpi CM5 pillowbox enclosure
* Crowdfunding of combined design spring 2027
* Have an application? Want to build your own hardware? Other ideas? Let's collaborate!

### Questions?

* ashen@jaseg.de

