# Diffraction lab

Can a scanning microscope collect six images of two different specimens and see exactly the same intensities? Move one of the six exposures to distinguish them.

## Check a plan before using the last exposure

Enter these lines in the terminal. The probe considers your supplied plan. It does not read the current session or spend any of its budget.

```text
lab diffraction
probe {"op":"preview","exposures":[[0,0,-3],[0,2,3],[2,0,3],[2,2,-3],[1,1,-3]]}
probe {"op":"preview","exposures":[[0,0,-3],[0,2,3],[2,0,3],[2,2,-3],[1,1,-3],[1,1,3]]}
```

Each setting is [row, column, plane]. Rows and columns range from 0 to 2 and the plane from -3 to 3. Five exposures in the first plan leave 58 settings, 28 of which can still identify all local degrees of freedom at generic parameters. The second plan repeats the central position with different defocus. A periodic ambiguity remains. The free preview counts unordered completions from all 63 offset and plane pairs. The interactive acquisition demo uses one focal plane to show actual pixel differences. See the [rank proof](../../experiments/parity/README.md) for assumptions and the effects of rounding.

## Try it

From the repository root, use Python 3.10 or newer with the standard library.

```sh
python3 -SB -m rockyscience.diffractionlab
python3 -SB -m rockyscience.diffractionlab 0 1 2 3 4 6
python3 -SB -m unittest discover -s tests -p 'test_diffractionlab.py'
```

The first command compares two layouts. The second checks your own six positions. Add `--json` to either command for the numerical report. No model, external data, credential or network access is required.

## In the RockyScience terminal

Start `python3 -m rockyscience tui` and try these two commands.

```text
lab diffraction
probe {"op":"compare"}
```

The nine numbers locate the **top left of the beam** as it moves over the specimen. Each position corresponds to a different 4 by 4 patch of a 6 by 6 array.

```text
0 1 2
3 4 5
6 7 8
```

At positions 0, 1, 2, 6, 7 and 8, all four corners appear in the images. Every vertical shift is even. Brighten alternating specimen rows and darken the other rows, and apply the reciprocal change to illumination. The two changes cancel at every measured position. The reported difference between the two cameras is zero and the local rank is 99.

Move position 7 to 4. At detector pixel 18 the readings become 0.7719773 and 0.8205506. The same striped pair is now distinguishable. The full differential has rank 101 at the teaching specimen.

To record two readings and submit the second layout, continue the session.

```text
acquire {"offset":1}
acquire {"offset":4}
submit {"offsets":[0,1,2,4,6,8]}
replay
```

* `probe {"offsets":[0,2,6,8]}` diagnoses any one to six distinct positions for free. Missing corners and parity patterns appear separately. The lab changes a missed corner when possible, otherwise it uses a cancelling stripe or checkerboard, then defaults to row stripes if no pattern cancels. The `selected` and `outside` results show a largest pixel difference inside and outside the proposal.
* `acquire` always compares the same pair with alternating rows, regardless of earlier probes. Recording readings is optional. You may use up to six different positions. A recorded position must belong to the submitted layout. Open a new lab to clear the record.
* `check` tests the same JSON as `submit` before committing it. A passing claim uses six distinct positions including all recorded readings, covers every corner, breaks all parity aliases and reaches rank 101. The terminal issues a teaching receipt and closes the session on successful submission.

## What the camera checks

[The camera](camera.py) defines deterministic complex specimen and illumination arrays from elementary functions. It multiplies the selected patch by the illumination, applies a normalized 6 by 6 discrete Fourier transform with zero padding, and squares the complex magnitudes. Charge moves to each horizontal and vertical neighbor with fractions 0.04 and 0.05 respectively, wrapping at the edges. Detector indices 0, 1, 5, 6 and 30 are masked after mixing, leaving 31 readings per exposure. Differences are rounded to ten decimal places for display.

The real Jacobian has 106 columns covering specimen and illumination log amplitudes and phases plus both blur coefficients. Reciprocal scaling, two constant phases and opposite linear phase ramps along the two axes leave all intensities unchanged. This gives a rank ceiling of 101. The lab computes numerical rank using partial row pivoting with an absolute threshold of 10⁻⁹. At this one public specimen and focal plane, eight of the 84 possible six-position sets reach that ceiling. The test suite checks every set. Full local rank leaves global ambiguities and noise sensitivity unresolved.

All data in both the integrated `lab diffraction` session and the standalone demo are public and synthetic.
