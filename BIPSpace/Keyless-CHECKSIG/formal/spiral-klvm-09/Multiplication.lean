import M31Addition

namespace SpiralKLVM09
open SpiralKLVM05

-- Mathematical model of the canonical/twisted arithmetic used by the
-- source multiplier. No interpreter or bytecode semantics are assumed.
def twistedAdjust (v : Int) : Int :=
  if 0 ≤ v then v-modulus else v

def twistedAdd (a b : Int) : Int :=
  twistedAdjust (a+(b+modulus))

theorem twistedAddRefinement (a b : Int) :
    twistedAdd (twist a) (twist b) = twist (result a b) := by
  unfold twistedAdd twistedAdjust twist result adjust intermediate
  unfold SpiralKLVM05.twist
  split <;> split <;> omega

inductive Digit where
  | zero | one | two | three

def digitValue : Digit → Int
  | .zero => 0
  | .one => 1
  | .two => 2
  | .three => 3

def table (a : Int) : Digit → Int
  | .zero => 0
  | .one => a
  | .two => result a a
  | .three => result (result a a) a

theorem tableCanonical (a : Int) (ha : canonical a) (d : Digit) :
    canonical (table a d) := by
  cases d with
  | zero =>
    change (0 : Int) ≤ 0 ∧ (0 : Int) < 2147483647
    constructor <;> decide
  | one => exact ha
  | two => exact resultRange a a ha ha
  | three => exact resultRange (result a a) a (resultRange a a ha ha) ha

theorem tableModulo (a : Int) (ha : canonical a) (d : Digit) :
    table a d = (a * digitValue d)%modulus := by
  have h2 := resultModulo a a ha ha
  have h3 := resultModulo (result a a) a (resultRange a a ha ha) ha
  unfold canonical at ha
  cases d <;> simp only [table,digitValue,modulus] at * <;> omega

def doubleTwice (r : Int) : Int :=
  result (result r r) (result r r)

theorem doubleTwiceCanonical (r : Int) (hr : canonical r) :
    canonical (doubleTwice r) :=
  resultRange (result r r) (result r r) (resultRange r r hr hr) (resultRange r r hr hr)

theorem doubleTwiceModulo (r : Int) (hr : canonical r) :
    doubleTwice r = (4*r)%modulus := by
  have h2 := resultModulo r r hr hr
  have h4 := resultModulo (result r r) (result r r)
    (resultRange r r hr hr) (resultRange r r hr hr)
  unfold doubleTwice
  simp only [modulus] at *
  omega

def advance (a r : Int) (d : Digit) : Int :=
  result (doubleTwice r) (table a d)

theorem advanceCanonical (a r : Int) (d : Digit)
    (ha : canonical a) (hr : canonical r) :
    canonical (advance a r d) :=
  resultRange _ _ (doubleTwiceCanonical r hr) (tableCanonical a ha d)

theorem advanceModulo (a r : Int) (d : Digit)
    (ha : canonical a) (hr : canonical r) :
    advance a r d = (4*r+a*digitValue d)%modulus := by
  have h := resultModulo (doubleTwice r) (table a d)
    (doubleTwiceCanonical r hr) (tableCanonical a ha d)
  have h4 := doubleTwiceModulo r hr
  have hd := tableModulo a ha d
  unfold advance
  simp only [modulus] at *
  omega

-- A radix-4 Horner scan. The leading bit is a digit 0 or 1;
-- the remaining fifteen digits represent successive pairs of bits.
def digitPrefix : List Digit → Int → Int
  | [], x => x
  | d::ds, x => digitPrefix ds (4*x+digitValue d)

def scan (a : Int) : List Digit → Int → Int
  | [], r => r
  | d::ds, r => scan a ds (advance a r d)

theorem scanCanonical (a : Int) (ds : List Digit) (r : Int)
    (ha : canonical a) (hr : canonical r) :
    canonical (scan a ds r) := by
  induction ds generalizing r with
  | nil => exact hr
  | cons d ds ih =>
    exact ih (advance a r d) (advanceCanonical a r d ha hr)

theorem scanRefinement (a : Int) (ds : List Digit) (r x : Int)
    (ha : canonical a) (hr : canonical r)
    (h : r = (a*x)%modulus) :
    scan a ds r = (a*digitPrefix ds x)%modulus := by
  induction ds generalizing r x with
  | nil => exact h
  | cons d ds ih =>
    change scan a ds (advance a r d) =
      (a*digitPrefix ds (4*x+digitValue d))%modulus
    apply ih (advance a r d) (4*x+digitValue d)
      (advanceCanonical a r d ha hr)
    have hs := advanceModulo a r d ha hr
    have he : a*(4*x+digitValue d) = 4*(a*x)+a*digitValue d := by
      rw [Int.mul_add, ← Int.mul_assoc a 4 x, Int.mul_comm a 4, Int.mul_assoc 4 a x]
    rw [he]
    simp only [modulus] at *
    omega

theorem scanFromZero (a : Int) (ds : List Digit)
    (ha : canonical a) :
    scan a ds 0 = (a*digitPrefix ds 0)%modulus := by
  apply scanRefinement a ds 0 0 ha
  · change (0 : Int) ≤ 0 ∧ (0 : Int) < 2147483647
    constructor <;> decide
  · simp [modulus]

end SpiralKLVM09

#print axioms SpiralKLVM09.twistedAddRefinement
#print axioms SpiralKLVM09.tableCanonical
#print axioms SpiralKLVM09.tableModulo
#print axioms SpiralKLVM09.doubleTwiceCanonical
#print axioms SpiralKLVM09.doubleTwiceModulo
#print axioms SpiralKLVM09.advanceCanonical
#print axioms SpiralKLVM09.advanceModulo
#print axioms SpiralKLVM09.scanCanonical
#print axioms SpiralKLVM09.scanRefinement
#print axioms SpiralKLVM09.scanFromZero
