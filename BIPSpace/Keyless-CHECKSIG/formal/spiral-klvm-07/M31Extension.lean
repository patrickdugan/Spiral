import M31Addition

namespace SpiralKLVM07
open SpiralKLVM05

-- Arithmetic on decoded canonical field representatives.
def subResult (a b : Int) : Int := adjust (a-b)
def negIntermediate (a : Int) : Int := modulus-a
def negResult (a : Int) : Int :=
  if negIntermediate a = modulus then 0 else negIntermediate a

theorem subIntermediateRange (a b : Int)
    (ha : canonical a) (hb : canonical b) :
    numeric (a-b) := by
  unfold canonical at ha hb
  unfold numeric
  simp only [modulus] at *
  constructor <;> omega

theorem subRange (a b : Int) (ha : canonical a) (hb : canonical b) :
    canonical (subResult a b) := by
  unfold canonical at ha hb
  unfold canonical subResult adjust
  simp only [modulus] at *
  split <;> constructor <;> omega

theorem subModulo (a b : Int) (ha : canonical a) (hb : canonical b) :
    subResult a b = (a-b) % modulus := by
  unfold canonical at ha hb
  unfold subResult adjust
  simp only [modulus] at *
  split <;> omega

theorem negIntermediateRange (a : Int) (ha : canonical a) :
    0 < negIntermediate a ∧ negIntermediate a ≤ modulus := by
  unfold canonical at ha
  unfold negIntermediate
  simp only [modulus] at *
  constructor <;> omega

theorem negRange (a : Int) (ha : canonical a) :
    canonical (negResult a) := by
  unfold canonical at ha
  unfold canonical negResult negIntermediate
  simp only [modulus] at *
  split <;> constructor <;> omega

theorem negModulo (a : Int) (ha : canonical a) :
    negResult a = (-a) % modulus := by
  unfold canonical at ha
  unfold negResult negIntermediate
  simp only [modulus] at *
  split <;> omega

def runSub (st : List Int) : Option (List Int) := do
  let s ← bin (· - ·) st
  match s with
  | d::tail => some (adjust d :: tail)
  | [] => none

def runNeg : List Int → Option (List Int)
  | a::tail => some (negResult a :: tail)
  | [] => none

theorem subStackRefinement (a b : Int) (tail : List Int)
    (ha : canonical a) (hb : canonical b) :
    runSub (b::a::tail) = some (((a-b)%modulus)::tail) := by
  change some (subResult a b :: tail) = _
  rw [subModulo a b ha hb]

theorem negStackRefinement (a : Int) (tail : List Int)
    (ha : canonical a) :
    runNeg (a::tail) = some (((-a)%modulus)::tail) := by
  change some (negResult a :: tail) = _
  rw [negModulo a ha]

theorem subEmptyRejects : runSub [] = none := rfl
theorem subSingletonRejects (a : Int) : runSub [a] = none := rfl
theorem negEmptyRejects : runNeg [] = none := rfl

end SpiralKLVM07

#print axioms SpiralKLVM07.subIntermediateRange
#print axioms SpiralKLVM07.subRange
#print axioms SpiralKLVM07.subModulo
#print axioms SpiralKLVM07.negIntermediateRange
#print axioms SpiralKLVM07.negRange
#print axioms SpiralKLVM07.negModulo
#print axioms SpiralKLVM07.subStackRefinement
#print axioms SpiralKLVM07.negStackRefinement
#print axioms SpiralKLVM07.subEmptyRejects
#print axioms SpiralKLVM07.subSingletonRejects
#print axioms SpiralKLVM07.negEmptyRejects
