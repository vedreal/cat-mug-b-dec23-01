# Design notes

Judge criteria, most important first: (1) on subject — square picture,
house cat sitting calmly beside a knocked-over coffee mug, looking
completely innocent; (2) story reads in an instant without a caption;
(3) expression/body language sells innocence; (4) clean square
composition, eye goes straight to the joke; (5) craft in light, colour
and rendering. The funniest frame is where innocence and evidence are
both obvious.

## Concepts drafted and scored against the rubric

1. **"Who, me?" raised paw (chosen)** — big orange tabby left, wide
   eyes glancing up-left away from the mug, one paw raised in a shrug
   with a coffee drip on the pad, red mug on its side right, big spill
   in the foreground with two paw prints in it, steam still rising.
   Scores: subject 5, instant story 5 (mug + spill + prints + drip),
   expression 5 (glance away + raised paw), composition 5 (cat left,
   evidence right/foreground, nothing else competing), craft 4.
2. **Speech bubble "I saw nothing."** — adds a caption the rubric says
   the picture should not need; text risks looking like a meme template
   and shrinks the cat. Subject 5, story 4, expression 4, composition 3,
   craft 3. Rejected: the denial is funnier acted than written.
3. **Halo over the cat's head** — one-note gag, reads as "angel cat"
   rather than "cat denying this specific spill"; weakens the evidence
   half of the joke. Story 3, expression 3. Rejected.
4. **Cat looking straight at viewer, deadpan, paws together** — clean
   and calm, but static; the glance away + raised paw is the funnier
   body language. Expression 4, composition 5. Kept as the base pose
   (front paws planted neatly) and combined with concept 1.
5. **Close-up face filling the frame, mug small in corner** — expression
   huge but the mug/spill become props; fails the "evidence just as
   obvious" test. Story 3, composition 3. Rejected.
6. **Cat mid-tip, paw still on the mug** — shows the crime, not the
   denial; the brief is a cat sitting calmly *beside* the already
   toppled mug looking innocent. Subject 2. Rejected.

## Iteration log

- v1: spill hidden behind the mug, paw prints landed on the cat's feet,
  steam rose from the raised paw, tile grid read as graph paper.
- v2: spill moved to a big foreground puddle, prints inside it, paw
  shifted clear of the face, tiles replaced by one quiet picture frame,
  front legs rounded, hind paws shrunk.
- v3 (final): spill drawn before the mug so the mug mouth stays fully
  visible sitting in the puddle; steam softened; whiskers shortened on
  the paw side. Checked at full size and as a thumbnail: cat, toppled
  mug and spill all read at once.

## Self-test

- `python3 main.py entry.png` → 1024x1024 RGB PNG, ~244 KB (< 1 MiB).
- `CAT_MUG_NO_PIL=1 python3 main.py /tmp/cat-mug-fallback.png` →
  pure-stdlib rasteriser + PNG encoder, 1024x1024, ~29 KB, visually
  near-identical (viewed both renders).
- Default output is `/output/entry.png` when `/output` exists.
