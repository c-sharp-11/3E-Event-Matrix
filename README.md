# 3E Event Matrix

**Modular MIDI event processor for Mozaic**

**Version 1.0**  
November 2026


# Overview

**3E Event Matrix** is a modular MIDI event processor for Mozaic.

It can connect **any MIDI event** to **any other MIDI event**. Filter them, transform them, convert them, or generate completely new events — all using the same simple matrix.

**Every field of every MIDI event can be transformed independently**. Event type, channel, number and value are processed separately, making it possible to build everything from simple MIDI filters to surprisingly complex event processors using the same small set of tools.

Event Matrix is designed to stay out of your way. Insert it anywhere in your MIDI signal path and have a Swiss Army knife at your disposal without disrupting the rest of your setup.

## Typical Applications

- MIDI filtering
- Event conversion, transformation and quantization
- MIDI mapping
- Performance controls, macros, button groups and scenes
- Channel routing, layering and rotation
- Scale quantization and harmonization
- Custom scales
- Note hold
- Keyboard splits
- Velocity curves
- Generative and probabilistic MIDI processing
- MIDI monitoring


## Installation

1. Insert a Mozaic instance into a MIDI channel in AUM and load the **3E Event Matrix** script.
2. Connect your devices:
    
    - MIDI Controller → **Event Matrix**
    - **Event Matrix** → Any MIDI-compatible instrument or plugin
    - Optional: **Event Matrix** → AUM MIDI Control
