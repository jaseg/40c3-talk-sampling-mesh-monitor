# Monitoring Security Meshes with Time Domain Reflectometry

## Intro

### 30 Minutes

![](boak-crop.svg)

### 30 Minutes

* 30 minutes is what David G. Boak from the US NSA said in 1981 the best secure enclosures could withstand a covert
  attacker, less covert much less.
* If the NSA can't do better, let's not kid ourselves - we won't either.
* If we can't prevent access to a computer, we can at least penalize it.
* The priority isn't intrusion prevention anymore, it's intrusion detection.

![](boak-title.svg)

### Physical Attacks

* Physical attacks can try to probe electrical signals, probe EM fields, inject glitches using electrical probes or
  lasers 
* Physical attacks are hard to defend against
* New attacks being shown all the time

> [!NOTE]
> requested permission to use photos by the folks at https://tee.fail 2026-12-17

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
> US112705, William B. Guernsey
![](US112705-drawings-page-1.png)
* There are many patents, going back the 19th century, for bank vaults with wires in their walls that break when someone
  uses a pickaxe on them

### Tamper sensor history

An 1866 patent already introduces the meandering trace layout used in today's security meshes
![](1866_patent_1.svg)

### Intrusion attempts

* Since the 19th century, this tech has changed, but some fundamental ideas have stayed the same since the invention of
  electricity
* Here's an example from a year ago where someone might have needed one of Guernsey's wires.
![](Tresorraum03.jpg)
![](screenshot-gelsenkirchen-dw.png)

### Recent History

* Mesh manufacturing evolved
* Knit, woven, or hand-laid wire meshes became printed circuits
* Sensing evolved with the proliferation of digital electronics
> [!NOTE]
> FIXME: screenshot of 1950ies era printed circuit mesh patent
* Callback to boak: Boak stated the NSA knew of mesh foils since mid-60ies
* Price came down from 430 k€ to 1500 € (inflation adjusted)

### Recent History

* HSMs are often said to use meshes, but they only really do at FIPS-140-\[23] Level 4!
* Today, payment terminals are the single most widespread application
* Some security ICs have meshes, but no active tamper response

![](photo-mesh-utimaco.jpg)

### Sensing Approaches

* In the 1800s, we started with galvanometers and wheatstone bridges
* Galvanometers have become comparators, but overall we're still just sensing continuity and maybe resistance
> [!NOTE]
> FIXME: pic of 1800s galvanometer AND pic of modern mesh, maybe IBM?

### Temperature Coefficieent

* Sensing resistance only provides a *blurry* view of mesh state
* Temperature stability is the limiting factor
    * Resistance increases by 3990 ppm / K when heating the whole mesh
    * 10 ppm / K when heating a 5 x 5 mm area

> [!NOTE]
> Add illustration of trace pattern with hole

### The Limits of Resistance Monitoring

* A mesh of 100 x 100 mm ^ 2 using a 150 µm traces has ~32 m of trace, at 1oz Cu that's ~110 Ω.
* Drilling a 300 µm hole here causes only a 0.65 mΩ change (6 ppm!)
    * That's the same as a 1.5 mK temperature change
    * Impossible to detect
* Even using two layers, a 200 um hole only adds ~1.1 mΩ (10 ppm, 2.5 mK)

![](single300_top.png)
![](double200_section.png)

### Time-Domain Sensing

* The solution to limited resistance resolution and temperature drift is to use time-domain sensing
* Idea: Send RF signal into the mesh, get information about its impedance across time
* Can resolve defects spatially
* But how?

## Time-Domain Reflectometry

### Time-Domain Reflectomery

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
* In a mesh, 1 ns corresponds to ~15 cm
    * Thus, we want edges sub-1 ns
* Modern digital circuits are *fast*
* Simple low-voltage CMOS outputs are often sub-1 ns risetime
* We tested a few options, and a straight FPGA IO pin was in the 200-300 ps range, so 3-5 cm spatial resolution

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

* We need to couple the strobe into the mesh
* We ned to couple echoes from the mesh into the sampler
* Conventional: Circulator or directional coupler
* We don't care if the sampler sees the strobe
* Three resistors do the job. Lossy, but who cares, just make the stimulus LOUDER

> [!NOTE]
> directional coupler image (two to choose from, wm commons, attribute!)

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
* RF schottkies are cheap and plenty fast
* BAT15-04W for instance goes past 10 GHz for 0.35 €

### Putting it all together

![](pic_board_setup_2_small.jpg)

### Experiment Results

![](full_plot_term.svg)
![](fig_drill_mod_shape_new.svg)

### Automatic Detection

![](plot-corr-example.png)

### Results: Broken or shorted traces

![](plot-corr-interrupt.png)
![](plot-corr-short.png)

### Results: Advanced attacks

![](plot-corr-iron.png)
![](plot-corr-probe.png)
![](plot-corr-wire.png)

### Results: Minimal Patches

![](plot-corr-patch.png)

### Results: Distinguishing Copies

![](plot-corr-puf.png)

## Make Your Own

### The Ashen Project

* In the Ashen project, I have built firmware and linux support for mesh monitoring and fast RAM deletion
* Part of that is the Yanartas HSM hardware platform
* Funded by Prototype Fund (software) and nlnet (hardware)
* You can use Ashen firmware and kernel drivers, and Yanartas hardware as a base for your own desings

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

* Even with perfect alignment, manufacturing tolerances mean you can't put the mesh right up the board edge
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

* Observation: conventional orthogonal layouts doesn't reach edges very well
* Solution: Use simulated annealing to make mesh cells conform to outlines better
* Based on https://inria.hal.science/hal-03185200/file/ClosedSpaceFillingCurve.pdf
* Integrated into yanartas-pillowbox tool
* Keeps mesh from crossing fold lines

![](pillowbox-mesh.jpg)

### Conclusion

* In 1870, you could get a bank vault with mesh walls (200 000 €) 
* In 1980, the NSA had a 1500 € mesh membrane
* Since 2000, large corporations can buy rackmount HSMs for > 20 000 €
* Now, you can build your own mesh for 150 €

### Outlook

* Sensing hardware is WIP right now
* Have a look at ashen for secure monitoring firmware
* rpi CM5 enclosure based on yanartas-pillowbox WIP
* Crowdfunding run spring 2027
* Have an application? Want to build your own hardware? Other ideas? Let's collaborate!

![](board_warp.jpg)

### Questions?

* ashen@jaseg.de

