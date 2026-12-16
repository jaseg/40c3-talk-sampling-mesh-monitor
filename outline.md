# Monitoring Security Meshes with Time Domain Reflectometry

## Intro

### 30 minutes

* 30 minutes is what David G. Boak from the US NSA said in 1981 the best secure enclosures could withstand a covert
  attacker.
* If the NSA can't do better, let's not kid ourselves - we won't either.
* If we can't prevent access to a computer, we can at least penalize it.
* The priority isn't intrusion prevention anymore, it's intrusion detection.

### Intrusion detection and tamper response

* To discourage attacks, we're looking for electronic tamper sensors.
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

### Recent History

* HSMs are often said to use meshes, but they only really do at FIPS-140-\[23] Level 4!
* Today, payment terminals are the single most widespread application
* Some security ICs have meshes, but no active tamper response
> [!NOTE]
> FIXME: Photo of taken apart payment terminal

### Sensing Approaches

* In the 1800s, we started with galvanometers and wheatstobe bridges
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

> [!NOTE]
> Add illustration of trace pattern with hole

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

> [!NOTE]
> Illustration of TDR

### How to Build a TDR

* A TDR consists of:
    * Fast edge gen
    * Coupler
    * Sampler
    * Adjustable phase timing generator
* Let's explore these components!

> [!NOTE]
> Block diagram

### Making fast edges

### Generating Timing

### Coupling Signals

### Fast Sampling: Making Pulses from Edges

### Fast Sampling Gates

## Make Your Own

### Make your own!

* What you'll need:
    * A mesh
    * A monitoring circuit
    * A continuous power supply
    * A chonky microcontroller

### The Ashen Project

### Ashen Firmware

### Yanartas Hardware

### Designing meshes

* You can design your own mesh.
* First, decide manufacturing process and material
* Then 3D shape and size needed
* Then structure size and electrical layout
* Then mesh trace layout approach
* Don't forget to account for cabling to the outside world!

> [!NOTE]
> illustration: mesh survey paper photos

### Dealing with Corners and Edges

* Even with perfect alignment, manufacturing tolerances mean you can't put the mesh right up the board edge
* Then, how do you build a mesh to cover a 3D shape?
* Two ways: Avoid corners (i.e. bend), or overlap meshes at corners
* Easy with FPC, harder with PCB
* shout-out inertial HSM approach for rigid PCBs

> [!NOTE]
> illustration: mesh survey paper photos

### Yanartas Pillowbox Generator

* yanartas-pillowbox is a design for an edge-protected mesh enclosure made from a single FPC
* There's an option to use two identical, smaller FPCs instead of one large one to save cost
* There's a (slopcoded, beware!) design tool
* Or you can draw your own, it's not that difficult. Just make paper mockups!

> [!NOTE]
> illustration: pillowbox prototype photo

### Isotropic Meshes with YPG

* Observation: Kimesh ortho doesn't reach edges very well
* Error up to one grid cell, average 0.5 cells
* Solution: Use simulated annealing to make mesh cells conform to outlines better
* Based on https://inria.hal.science/hal-03185200/file/ClosedSpaceFillingCurve.pdf
* Integrated into yanartas-pillowbox tool
* Keeps mesh from crossing fold lines

> [!NOTE]
> illustration: pillowbox detail photo

### Outlook

* Sensing hardware is WIP right now
* Have a look at ashen for secure monitoring firmware
* rpi CM5 enclosure based on yanartas-pillowbox WIP
* Crowdfunding run spring 2027

### Questions?

* ashen@jaseg.de


