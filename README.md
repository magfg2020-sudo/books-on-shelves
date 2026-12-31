# Books on Shelves

A free Blender add-on: click a shelf and it fills with books. It brings its own books, so you need no models.

![A library wall with seven rows of old and new books and an orange figure in front](docs/hero.jpg)

## Install

Blender 4.2 or newer.

1. Download [`books_on_shelves-1.0.0.zip`](release/books_on_shelves-1.0.0.zip) (don't unpack it).
2. Drag it into Blender, or use *Edit > Preferences > Get Extensions > ⌄ > Install from Disk*.

## Use

1. Press **N** in the 3D Viewport and open the **Books** tab.
2. Select your bookcase.
3. Press **Fill Selected Shelves**.

![The same white bookcase twice: empty with two vases, and filled with books around the vases](docs/before.jpg)

| Button | What it does |
|---|---|
| Fill Selected Shelves | Finds the boards of all selected objects and fills them. Dividers, back panels and things that stand there are left free. |
| Click Shelves or Drag a Row | Click one compartment to fill it. Or press and drag along a table or board for a row of any length. Backspace removes the last one, Enter finishes. |
| Row at the 3D Cursor | A row without a shelf. |
| Other Books | Puts other books on all selected shelves. |
| Same for All Selected | Gives the settings of the active books to the others. |
| Make Plain Mesh | Ends the settings, to model on by hand. |

Style, fullness, book size, thickness, leaning books, piles and tidiness can be changed at any time.

![Five shelves, one per style: mixed, old library, paperbacks, calm colours, sets](docs/styles.jpg)

From top to bottom: Mixed, Old library, Paperbacks, Calm colours, Sets.

## Good to know

- Each bookcase gets one object with all its books, about 25 faces per book. Set *Round spines* to 1 to make it lighter.
- The titles are made of small dots. They look like writing from a normal distance, but nobody can read them. For a close-up of a single book, take a modelled one.
- Colours, titles and gold lines come from materials. Put your own material in the slots (cover, spine, pages) and it stays when you change settings.
- The shelf must be a mesh with flat, level boards, up to 80 cm deep. Round and sloping shelves are not found.
- Boards with nothing above them are skipped unless they are all you selected. Tick *Also on top* in the box at the bottom left to fill them too.
- Without a back panel the books look at the side you are looking from.
- The books move with the shelf. If you change the shape of the shelf, delete the books and fill it again.
- Sizes assume real units: 1 Blender unit is 1 m at the default unit scale. For other scales change *Book size*.

The figure in the picture is from [Scale People](https://github.com/magfg2020-sudo/scale-people), a free add-on too, like [Doors and Windows](https://github.com/magfg2020-sudo/doors-windows), [Roofs](https://github.com/magfg2020-sudo/roofs), [String Lights and Garlands](https://github.com/magfg2020-sudo/string-lights) and [Railings and Fences](https://github.com/magfg2020-sudo/railings-fences). New: [Paths and Paving](https://github.com/magfg2020-sudo/paths-paving) lays cobbles, bricks and slabs. New: [Curtains and Blinds](https://github.com/magfg2020-sudo/curtains-blinds) hangs curtains at your windows.

Want to build it with Geometry Nodes? [Fill a bookshelf with books](https://magfg2020-sudo.github.io/people-silhouettes/books-on-a-shelf.html), with a free .blend file.

## Tests

`bash test/run.sh` builds the zip and runs all tests in two Blender versions, with real mouse clicks. `test/plan.py` checks 3,000 random rows: no book in another one, none outside the shelf. The paths to Blender are at the top of `run.sh`.

The code was written with the help of AI. License: GPL-3.0-or-later. Found a fault? [Open an issue](https://github.com/magfg2020-sudo/books-on-shelves/issues).
