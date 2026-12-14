# Monitoring Security Meshes with Time Domain Reflectometry

## What's a Security Mesh?

* Security Meshes are circuits covering an area that are used to detect drilling or cutting through that area
* In the rest of this talk, we'll call them Tamper-Sensing Mesh (TSM)

### Who Came Up With Them?

* The earliest use I found was for protecting bank vault walls in the 1800s
* Other uses include nuclear bombs, and (commonly!) card payment terminals

### The Ashen Project

* Ashen is a software stack for open-source HSMs
* Tamper monitoring microcontroller firmware
* Linux kernel driver
* Fast erase on alarm
* Secret key handling through TPM
* Secure heartbeat link

### Yanartas Hardware Roadmap

* Now: TDR mesh sensing proto
* Now: Pi CM5 carrier
* Next up: Environmental sensor proto
* Then: System integration w/ mech design
* Future: IHSM integration

## Time Domain Reflectowhat Exactly?

### Making Fast Edges

### Equivalent-Time Sampling

* Instead of sampling in real time, sample a little bit of each waveform, then re-assemble
* Sample a single point, move when you're sampling
* Used by old scopes, rare today

> [!NOTE]
> illustration: waveform diagram with sampling points

> [!NOTE]
> illustration: old tek scope

### Sampling on the Cheap

* We have fast edges, let's make fast pulses
    * Clipline
* Use four-diode sampling gate
    * RF schottkies are cheap
    * BAT15-04W integrates two in a convenient package

> [!NOTE]
> illustration: sampling gate schematic

> [!NOTE]
> illustration: BAT15-04W photo

## Make your own!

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

> [!NOTE]
> illustration: mesh survey paper photos

### Segmenting Meshes

* TDR pulses are very high bandwidth and resolve a lot of detail about a mesh
* Dielectric absorption and ohmic losses due to skin effect limit the reach of high-frequency components to a few meters
  of mesh trace
* Splitting a mesh into smaller segments becomes necessary to cover large areas while maintaining good TDR fidelity

> [!NOTE]
> illustration: ypb segment plot on rectangular mesh

### Ortholinear Meshes with Kimesh

* A simple mesh layout algorithm: Overlay area with grid, build mesh from tiles using random depth first walk.
* Covers arbitrary shapes
* Handles any number of traces
* Now in a Kicad near you!
* Side note: Also good for PCB heaters ;)

> [!NOTE]
> illustration: layout algorithm steps

> [!NOTE]
> illustration: layout output detail crop

### Dealing with Corners and Edges

* Even with perfect alignment, manufacturing tolerances mean you can't put the mesh right up the board edge
* Then, how do you build a mesh to cover a 3D shape?
* Two ways: Avoid corners (i.e. bend), or overlap meshes at corners
* Easy with FPC, harder with PCB
* shout-out inertial HSM approach for rigid PCBs

> [!NOTE]
> illustration: mesh survey paper photos

### yanartas-pillowbox 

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

## Outlook

* Sensing hardware is WIP right now
* Have a look at ashen for secure monitoring firmware
* rpi CM5 enclosure based on yanartas-pillowbox WIP
* Crowdfunding run spring 2027

## Concat Information

* ashen@jaseg.de

