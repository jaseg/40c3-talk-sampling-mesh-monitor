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

## Time-Domain Reflectometry

### Time-Domain Sensing

* 

###

> ![from: Ashton Carter et al., eds. Managing Nuclear Operations. Washington, D.C: Brookings Institution, 1987. 751 pp.
ISBN: 978-0-8157-1313-5.](pal-membrane.svg)
