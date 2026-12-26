# Transformer interior

How a language model chooses the next word. Technique: **a software mechanism as solid objects, with one example followed from the input to the output**.

| Seconds | Step | Picture |
|---|---|---|
| 0 to 4 | The system | a stack of printed matrix plates |
| 4 to 8 | Token embeddings | four words, each becoming a column of numbers |
| 8 to 12.5 | Self-attention | arcs between the words; one bright path carries context from "river" to "its" |
| 12.5 to 17 | Transformer layers | the plates apart, signals passing through attention and feedforward again and again |
| 17 to 21.5 | Softmax | scores become probabilities, drawn as towers with their values |
| 21.5 to 24 | The output | the sentence gets its last word |

What to borrow

- The same example (four words) goes through every step, and each word keeps its colour.
- One path is bright and the others stay visible behind it. That is how a many-to-many relation stays readable.
- The equation appears beside what it computes, and the towers and the percentages come from the same normalised values.
- Text sits on the 2D canvas over the 3D picture, so it stays sharp.

All vectors, weights and scores are invented and marked on screen as example values. Look at 2, 6, 10.6, 14.8, 20 and 23 s.
