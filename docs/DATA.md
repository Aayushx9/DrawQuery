# Data and evaluation
No external dataset. `models/generator.py` draws 2 to 4 entities in a grid with known keys. Half the cases mark keys on attributes, half show only 1 and N labels. 20 seeds per condition and style.

The first version of box detection failed on wavy separators and was fixed using these diagrams. Deskewing and upscaling were added after the rotation and half-resolution conditions failed completely. Treat the clean and wobbly scores as development results, not a held-out benchmark.
