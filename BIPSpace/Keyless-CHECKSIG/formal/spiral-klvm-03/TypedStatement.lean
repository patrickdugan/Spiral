import Authorization

namespace SpiralKLVM03

-- Logical coordinates AFTER independently checked byte decoding.
-- These are not Script instructions or a runtime decoder.
abbrev M31 := Fin 2147483647

inductive Shape where
  | scalar
  | complex
  | quartic
  deriving DecidableEq

def Value : Shape → Type
  | .scalar => M31
  | .complex => M31 × M31
  | .quartic => (M31 × M31) × (M31 × M31)

def width : Shape → Nat
  | .scalar => 1
  | .complex => 2
  | .quartic => 4

-- Native semantic pairs are (real,imag); the source BVar coordinate
-- order is reversed within each pair and across the two QM31 halves.
def coordinates : (k : Shape) → Value k → List M31
  | .scalar, x => [x]
  | .complex, (r,i) => [i,r]
  | .quartic, ((ar,ai),(br,bi)) => [bi,br,ai,ar]

def readCoordinates : (k : Shape) → List M31 → Option (Value k)
  | .scalar, [x] => some x
  | .complex, [i,r] => some (r,i)
  | .quartic, [bi,br,ai,ar] => some ((ar,ai),(br,bi))
  | _, _ => none

theorem coordinateWidth (k : Shape) (v : Value k) :
    (coordinates k v).length = width k := by
  cases k with
  | scalar => rfl
  | complex => rcases v with ⟨r,i⟩; rfl
  | quartic => rcases v with ⟨⟨ar,ai⟩,⟨br,bi⟩⟩; rfl

theorem coordinateRoundTrip (k : Shape) (v : Value k) :
    readCoordinates k (coordinates k v) = some v := by
  cases k with
  | scalar => rfl
  | complex => rcases v with ⟨r,i⟩; rfl
  | quartic => rcases v with ⟨⟨ar,ai⟩,⟨br,bi⟩⟩; rfl

theorem coordinatesInjective (k : Shape) (x y : Value k)
    (h : coordinates k x = coordinates k y) : x = y := by
  have e := congrArg (readCoordinates k) h
  rw [coordinateRoundTrip,coordinateRoundTrip] at e
  exact Option.some.inj e

-- A defensive logical range check. No ScriptNum/byte normalization
-- or field arithmetic implementation is claimed by this definition.
def admitCoordinate (n : Nat) : Option M31 :=
  if h : n < 2147483647 then some ⟨n,h⟩ else none

theorem admittedCoordinateRoundTrip (x : M31) :
    admitCoordinate x.val = some x := by
  simp [admitCoordinate,x.isLt]

theorem admittedCoordinateRange (n : Nat) (x : M31)
    (h : admitCoordinate n = some x) : n < 2147483647 := by
  by_cases ok : n < 2147483647
  · exact ok
  · simp [admitCoordinate,ok] at h

-- The public application statement is deliberately a semantic record.
-- Its actual encoding, circuit identity and cryptographic checks remain
-- separate refinement obligations.
structure Statement where
  circuitId : Nat
  parameterId : Nat
  application : SpiralKLVM01.Claim
  publicInputs : List Nat
  publicOutputs : List Nat

def CheckedStatement
    (verify : Nat → Statement → Nat → Prop)
    (boundaryOK : Statement → Nat → Prop)
    (p : Nat) (s : Statement) (boundary : Nat) : Prop :=
  verify p s boundary ∧ boundaryOK s boundary

-- A verifier result about an internal boundary value is usable only
-- after the separately specified public boundary condition is justified.
theorem checkedPublicStatementSound
    (verify : Nat → Statement → Nat → Prop)
    (boundaryOK : Statement → Nat → Prop)
    (relation : Nat → SpiralKLVM01.Claim → Prop)
    (proofSound : ∀ p s b, CheckedStatement verify boundaryOK p s b →
      relation p s.application)
    (p : Nat) (certified actual : Statement) (b : Nat)
    (checked : CheckedStatement verify boundaryOK p certified b)
    (bind : certified = actual) :
    relation p actual.application := by
  rw [← bind]
  exact proofSound p certified b checked

-- If a checker binds only a projection of a statement, soundness
-- requires the application relation to be closed on the admitted
-- projection fibers. This is a specification criterion, not a
-- cryptographic construction or an attack algorithm.
def ProjectedAccept {S V : Type} (project : S → V)
    (valid : S → Prop) (actual : S) : Prop :=
  ∃ certified, valid certified ∧ project certified = project actual

theorem projectionSoundIffFiberClosure {S V : Type}
    (project : S → V) (valid : S → Prop) :
    (∀ actual, ProjectedAccept project valid actual → valid actual) ↔
    (∀ a b, valid a → project a = project b → valid b) := by
  constructor
  · intro sound a b ha eq
    exact sound b ⟨a,ha,eq⟩
  · intro closed actual ⟨certified,h,eq⟩
    exact closed certified actual h eq

end SpiralKLVM03

#print axioms SpiralKLVM03.coordinateWidth
#print axioms SpiralKLVM03.coordinateRoundTrip
#print axioms SpiralKLVM03.coordinatesInjective
#print axioms SpiralKLVM03.admittedCoordinateRoundTrip
#print axioms SpiralKLVM03.admittedCoordinateRange
#print axioms SpiralKLVM03.checkedPublicStatementSound
#print axioms SpiralKLVM03.projectionSoundIffFiberClosure
