import Lean

namespace SpiralKLVM05

-- Arithmetic model on already decoded signed integers. It contains
-- no Bitcoin bytecode, cryptographic operations or transaction logic.
def modulus : Int := 2147483647
def canonical (a : Int) : Prop := 0 ≤ a ∧ a < modulus
def numeric (a : Int) : Prop := -modulus ≤ a ∧ a ≤ modulus
def twist (b : Int) : Int := b - modulus
def intermediate (a b : Int) : Int := a + twist b
def adjust (v : Int) : Int := if v < 0 then v + modulus else v
def result (a b : Int) : Int := adjust (intermediate a b)

theorem twistRange (b : Int) (hb : canonical b) :
    -modulus ≤ twist b ∧ twist b < 0 := by
  unfold canonical at hb
  unfold twist
  simp only [modulus] at *
  constructor <;> omega

theorem intermediateRange (a b : Int) (ha : canonical a) (hb : canonical b) :
    -modulus ≤ intermediate a b ∧ intermediate a b < modulus := by
  unfold canonical at ha hb
  unfold intermediate twist
  simp only [modulus] at *
  constructor <;> omega

theorem resultRange (a b : Int) (ha : canonical a) (hb : canonical b) :
    canonical (result a b) := by
  unfold canonical at ha hb
  unfold canonical result adjust intermediate twist
  simp only [modulus] at *
  split <;> constructor <;> omega

theorem resultCongruence (a b : Int) (_ha : canonical a) (_hb : canonical b) :
    a + b = result a b ∨ a + b = result a b + modulus := by
  unfold result adjust intermediate twist
  split <;> omega

theorem resultModulo (a b : Int) (ha : canonical a) (hb : canonical b) :
    result a b = (a+b) % modulus := by
  unfold canonical at ha hb
  unfold result adjust intermediate twist
  simp only [modulus] at *
  split <;> omega

-- Numeric operands and every arithmetic result fit the signed
-- four-byte magnitude range, assuming the field input contract.
theorem allNumeric (a b : Int) (ha : canonical a) (hb : canonical b) :
    numeric a ∧ numeric b ∧ numeric modulus ∧
    numeric (twist b) ∧ numeric (intermediate a b) ∧ numeric (result a b) := by
  have ht := twistRange b hb
  have hi := intermediateRange a b ha hb
  have hr := resultRange a b ha hb
  unfold canonical at ha hb hr
  unfold numeric
  simp only [modulus] at *
  exact ⟨⟨by omega,by omega⟩,⟨by omega,by omega⟩,
    ⟨by omega,by omega⟩,⟨by omega,by omega⟩,
    ⟨by omega,by omega⟩,⟨by omega,by omega⟩⟩

-- Top-first local stack semantics, separate from byte decoding.
def bin (f : Int → Int → Int) : List Int → Option (List Int)
  | b::a::rest => some (f a b :: rest)
  | _ => none

def runAdd (st : List Int) : Option (List Int) := do
  let x ← bin (· - ·) (modulus::st)
  let y ← bin (· + ·) x
  match y with
  | v::rest => some (adjust v::rest)
  | [] => none

theorem addStackEffect (a b : Int) (tail : List Int) :
    runAdd (b::a::tail) = some (result a b :: tail) := rfl

theorem addStackRefinement (a b : Int) (tail : List Int)
    (ha : canonical a) (hb : canonical b) :
    runAdd (b::a::tail) = some (((a+b)%modulus)::tail) := by
  rw [addStackEffect,resultModulo a b ha hb]

theorem emptyStackRejected : runAdd [] = none := rfl

theorem singletonStackRejected (a : Int) : runAdd [a] = none := rfl

end SpiralKLVM05

#print axioms SpiralKLVM05.twistRange
#print axioms SpiralKLVM05.intermediateRange
#print axioms SpiralKLVM05.resultRange
#print axioms SpiralKLVM05.resultCongruence
#print axioms SpiralKLVM05.resultModulo
#print axioms SpiralKLVM05.allNumeric
#print axioms SpiralKLVM05.addStackEffect
#print axioms SpiralKLVM05.addStackRefinement
#print axioms SpiralKLVM05.emptyStackRejected
#print axioms SpiralKLVM05.singletonStackRejected
