# Four-inch, 30-key Pocket R5

Engineering revision in routing. The KiCad schematic combines the 30-key Pocket, the four-contact V4 USB data and charging dock, and one rear-left KOTL C0820B006F haptic motor. Its two trimmed leads solder to separate rear lands. U961, a TI DRV2605LDGSR, drives the motor from the 3.3 V system supply and uses the existing system I²C bus. The motor installs after reflow. Its center is 13.0 mm in from the rear-left edge and 13.9 mm above the bottom.

The dock lands use the coordinates of the V4 spring strip. The native USB-C and dock data paths meet at U951. U952 selects the input supply. The complete schematic passed KiCad ERC. Copper verification is in progress.
