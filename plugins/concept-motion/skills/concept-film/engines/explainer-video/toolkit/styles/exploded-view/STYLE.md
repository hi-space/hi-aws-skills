# Exploded view

Why a liquid-cooled compute node still needs fans: the assembled node opens layer by layer, and the coolant, the air, the data and the heat each show their own path. Technique: **separate the layers in the order they are built, then send each flow through them**.

| Seconds | Step | Picture |
|---|---|---|
| 0 to 3.7 | The question | the assembled node with both fans turning |
| 3.7 to 8 | Coolant | the cover is cut open; blue supply passes through the copper and leaves orange |
| 8 to 13 | Air | fans, cooler and package lift apart; air goes round the cooler to the power stages |
| 13 to 18.5 | Data | closer on the package: memory stacks, interposer, dies, green pulses between them |
| 18.5 to 24 | Heat | everything open and cut; heat rises from the dies into the vapor chamber and the fins |

What to borrow

- Layers separate along one axis from the same zero, so each one can be traced back to its place. The board stays where it is.
- Cut the cover at a chosen depth and close the metal at the cut, so the wall is visibly solid.
- Every flow has a colour and a direction of its own. Pulses move, the pipe does not.
- Names stand in two columns at the sides, with lines to points on the moving parts. In portrait the names go above and below.
- Repeated parts (pins, fins, vias) are instanced, and the textures are painted once from a seed.

The node is an illustrative design, not a product; fin spacing, layer distance and flow speed are exaggerated. Look at 1, 6, 11.5, 17 and 23.5 s.
