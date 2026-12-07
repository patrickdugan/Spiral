import M31Extension

namespace SpiralKLVM08
open SpiralKLVM05 SpiralKLVM07

-- Semantic coordinates in a fixed, independently justified order.
abbrev Coordinates (n : Nat) := Fin n → Int

def CanonicalVector {n : Nat} (x : Coordinates n) : Prop :=
  ∀ i, canonical (x i)

def liftBinary {n : Nat} (f : Int → Int → Int)
    (x y : Coordinates n) : Coordinates n := fun i => f (x i) (y i)

def liftUnary {n : Nat} (f : Int → Int)
    (x : Coordinates n) : Coordinates n := fun i => f (x i)

theorem addCoordinates {n : Nat} (x y : Coordinates n)
    (hx : CanonicalVector x) (hy : CanonicalVector y) :
    liftBinary result x y = liftBinary (fun a b => (a+b)%modulus) x y := by
  funext i
  exact resultModulo (x i) (y i) (hx i) (hy i)

theorem subCoordinates {n : Nat} (x y : Coordinates n)
    (hx : CanonicalVector x) (hy : CanonicalVector y) :
    liftBinary subResult x y = liftBinary (fun a b => (a-b)%modulus) x y := by
  funext i
  exact subModulo (x i) (y i) (hx i) (hy i)

theorem negCoordinates {n : Nat} (x : Coordinates n)
    (hx : CanonicalVector x) :
    liftUnary negResult x = liftUnary (fun a => (-a)%modulus) x := by
  funext i
  exact negModulo (x i) (hx i)

theorem addCanonical {n : Nat} (x y : Coordinates n)
    (hx : CanonicalVector x) (hy : CanonicalVector y) :
    CanonicalVector (liftBinary result x y) := by
  intro i
  exact resultRange (x i) (y i) (hx i) (hy i)

theorem subCanonical {n : Nat} (x y : Coordinates n)
    (hx : CanonicalVector x) (hy : CanonicalVector y) :
    CanonicalVector (liftBinary subResult x y) := by
  intro i
  exact subRange (x i) (y i) (hx i) (hy i)

theorem negCanonical {n : Nat} (x : Coordinates n)
    (hx : CanonicalVector x) :
    CanonicalVector (liftUnary negResult x) := by
  intro i
  exact negRange (x i) (hx i)

-- Top-first boundary model for the pinned coordinate order. A primitive
-- implementation must independently establish this exact routing.
def binary2 (f : Int → Int → Int) : List Int → Option (List Int)
  | b0::b1::a0::a1::tail => some (f a0 b0::f a1 b1::tail)
  | _ => none

def binary4 (f : Int → Int → Int) : List Int → Option (List Int)
  | b0::b1::b2::b3::a0::a1::a2::a3::tail =>
      some (f a0 b0::f a1 b1::f a2 b2::f a3 b3::tail)
  | _ => none

def unary2 (f : Int → Int) : List Int → Option (List Int)
  | a0::a1::tail => some (f a0::f a1::tail)
  | _ => none

def unary4 (f : Int → Int) : List Int → Option (List Int)
  | a0::a1::a2::a3::tail => some (f a0::f a1::f a2::f a3::tail)
  | _ => none

theorem binary2Contract (f g : Int → Int → Int)
    (a0 a1 b0 b1 : Int) (tail : List Int)
    (h0 : f a0 b0 = g a0 b0) (h1 : f a1 b1 = g a1 b1) :
    binary2 f (b0::b1::a0::a1::tail) =
      some (g a0 b0::g a1 b1::tail) := by
  simp only [binary2,h0,h1]

theorem binary4Contract (f g : Int → Int → Int)
    (a0 a1 a2 a3 b0 b1 b2 b3 : Int) (tail : List Int)
    (h0 : f a0 b0 = g a0 b0) (h1 : f a1 b1 = g a1 b1)
    (h2 : f a2 b2 = g a2 b2) (h3 : f a3 b3 = g a3 b3) :
    binary4 f (b0::b1::b2::b3::a0::a1::a2::a3::tail) =
      some (g a0 b0::g a1 b1::g a2 b2::g a3 b3::tail) := by
  simp only [binary4,h0,h1,h2,h3]

theorem unary2Contract (f g : Int → Int) (a0 a1 : Int)
    (tail : List Int) (h0 : f a0 = g a0) (h1 : f a1 = g a1) :
    unary2 f (a0::a1::tail) = some (g a0::g a1::tail) := by
  simp only [unary2,h0,h1]

theorem unary4Contract (f g : Int → Int) (a0 a1 a2 a3 : Int)
    (tail : List Int) (h0 : f a0 = g a0) (h1 : f a1 = g a1)
    (h2 : f a2 = g a2) (h3 : f a3 = g a3) :
    unary4 f (a0::a1::a2::a3::tail) =
      some (g a0::g a1::g a2::g a3::tail) := by
  simp only [unary4,h0,h1,h2,h3]

end SpiralKLVM08

#print axioms SpiralKLVM08.addCoordinates
#print axioms SpiralKLVM08.subCoordinates
#print axioms SpiralKLVM08.negCoordinates
#print axioms SpiralKLVM08.addCanonical
#print axioms SpiralKLVM08.subCanonical
#print axioms SpiralKLVM08.negCanonical
#print axioms SpiralKLVM08.binary2Contract
#print axioms SpiralKLVM08.binary4Contract
#print axioms SpiralKLVM08.unary2Contract
#print axioms SpiralKLVM08.unary4Contract
