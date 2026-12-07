import Lean

namespace SpiralKLVM02

-- An abstract, typed access trace. Slot IDs represent positions in a
-- separately authenticated fixed schedule; the upstream digest need not
-- explicitly serialize slot IDs. Values here are semantic values.
structure Access (V : Type) where
  slot : Nat
  value : V

def encodedLog {V D : Type} (enc : Nat → V → D)
    (xs : List (Access V)) : List (Nat × D) :=
  xs.map (fun e => (e.slot,enc e.slot e.value))

def canonicalLog {V D : Type} (enc : Nat → V → D)
    (memory : Nat → V) (schedule : List Nat) : List (Nat × D) :=
  schedule.map (fun i => (i,enc i (memory i)))

def Coherent {V : Type} (memory : Nat → V)
    (xs : List (Access V)) : Prop :=
  ∀ e, e ∈ xs → e.value = memory e.slot

theorem canonicalRowSound {V D : Type} (enc : Nat → V → D)
    (memory : Nat → V) (schedule : List Nat) (row : Nat × D)
    (h : row ∈ canonicalLog enc memory schedule) :
    row.2 = enc row.1 (memory row.1) := by
  obtain ⟨i,_,rfl⟩ := List.mem_map.mp h
  rfl

-- No assumption of global injectivity of a finite digest. The caller
-- must establish binding for the admitted, typed access values, and
-- equality of encoded rows from the actual closure and fixed schedule.
theorem closedLogCoherent {V D : Type} (enc : Nat → V → D)
    (memory : Nat → V) (schedule : List Nat) (xs : List (Access V))
    (closed : encodedLog enc xs = canonicalLog enc memory schedule)
    (binding : ∀ e, e ∈ xs →
      enc e.slot e.value = enc e.slot (memory e.slot) →
      e.value = memory e.slot) :
    Coherent memory xs := by
  intro e he
  apply binding e he
  have hm : (e.slot,enc e.slot e.value) ∈ encodedLog enc xs :=
    List.mem_map.mpr ⟨e,he,rfl⟩
  rw [closed] at hm
  exact canonicalRowSound enc memory schedule _ hm

def allEvents {V : Type} (stages : List (List (Access V))) : List (Access V) :=
  stages.flatMap id

theorem stageCoherence {V : Type} (memory : Nat → V)
    (stages : List (List (Access V))) (stage : List (Access V))
    (present : stage ∈ stages)
    (whole : Coherent memory (allEvents stages)) :
    Coherent memory stage := by
  intro e he
  exact whole e (List.mem_flatMap.mpr ⟨stage,present,he⟩)

theorem coherentReadAgreement {V : Type} (memory : Nat → V)
    (xs ys : List (Access V)) (x y : Access V)
    (hx : Coherent memory xs) (hy : Coherent memory ys)
    (mx : x ∈ xs) (my : y ∈ ys) (sameSlot : x.slot = y.slot) :
    x.value = y.value := by
  calc
    x.value = memory x.slot := hx x mx
    _ = memory y.slot := congrArg memory sameSlot
    _ = y.value := (hy y my).symm

-- Final closure plus admitted typed binding yields one memory
-- interpretation for all local checks. Local refinement and the
-- final application relation remain separate obligations.
theorem closedStageRefinement {V D : Type}
    (enc : Nat → V → D) (memory : Nat → V) (schedule : List Nat)
    (stages : List (List (Access V)))
    (localOK : List (Access V) → Prop)
    (semanticOK : (Nat → V) → List (Access V) → Prop)
    (closed : encodedLog enc (allEvents stages) =
      canonicalLog enc memory schedule)
    (binding : ∀ e, e ∈ allEvents stages →
      enc e.slot e.value = enc e.slot (memory e.slot) →
      e.value = memory e.slot)
    (checks : ∀ es, es ∈ stages → localOK es)
    (refineLocal : ∀ es, es ∈ stages → Coherent memory es →
      localOK es → semanticOK memory es) :
    ∀ es, es ∈ stages → semanticOK memory es := by
  have hw := closedLogCoherent enc memory schedule (allEvents stages) closed binding
  intro es hm
  exact refineLocal es hm (stageCoherence memory stages es hm hw) (checks es hm)

end SpiralKLVM02

#print axioms SpiralKLVM02.canonicalRowSound
#print axioms SpiralKLVM02.closedLogCoherent
#print axioms SpiralKLVM02.stageCoherence
#print axioms SpiralKLVM02.coherentReadAgreement
#print axioms SpiralKLVM02.closedStageRefinement
