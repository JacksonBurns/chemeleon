# GCTM clause motifs — `tdcommons/dili` seed 42

Grid S=101, cap W=64, clauses=500, filter=(2, 2), banks=1

Literal grammar (window-relative): a 2x2 filter window slides over the S x S grid; 'bond motif (+py,+px)' = the adjacency cell (anchor+py, anchor+px) is a bond; 'feature <F> of node (+py,+px)' = node-feature row F on that grid cell; 'NOT ...' = the negated literal. Clause parity: POS clauses ADD their weight to the class vote, NEG subtract. Coord literals (anchor row>/col>) localize the motif on the grid.

## bank 0 class 1 — top 4 clauses

- **w=37 NEG**: bond motif (+1,+0) AND adjacency diagonal (+1,+1) AND NOT anchor row>5 AND NOT anchor row>14 AND NOT anchor row>22 AND NOT anchor row>47 AND NOT anchor col>25
- **w=21 POS**: bond motif (+1,+0) AND NOT anchor row>5 AND NOT anchor col>2
- **w=20 POS**: anchor row>90 AND anchor row>96 AND anchor row>97 AND adjacency diagonal (+0,+0) AND bond motif (+0,+1) AND NOT anchor col>10 AND NOT anchor col>11
- **w=19 POS**: anchor row>95 AND anchor row>97 AND adjacency diagonal (+0,+0) AND NOT anchor col>1 AND NOT anchor col>6

## bank 0 class 0 — top 4 clauses

- **w=43 NEG**: anchor row>97 AND adjacency diagonal (+0,+0) AND bond motif (+0,+1) AND NOT anchor col>3
- **w=28 NEG**: anchor col>8 AND adjacency diagonal (+0,+0) AND bond motif (+0,+1) AND NOT anchor row>8 AND NOT anchor row>15 AND NOT anchor row>20 AND NOT anchor row>21
- **w=24 POS**: bond motif (+1,+0) AND adjacency diagonal (+1,+1) AND NOT anchor row>8 AND NOT anchor row>10 AND NOT anchor row>12 AND NOT anchor col>4
- **w=23 POS**: adjacency diagonal (+0,+0) AND NOT anchor row>8 AND NOT anchor col>8

## spot check: clause 447 (w=37) windows

- fires on graph #7 `O=C(O)COc1nn(Cc2ccccc2)c2ccccc12` at window (row 1, col 3):
```
0 0
1 1
```