import Lean

namespace SpiralKLVM04

-- Stack lists are top-first. These abstract operations work on labels
-- or already decoded values; they do not emit or interpret Bitcoin Script.
def extractAt {A : Type} : Nat → List A → Option (A × List A)
  | _, [] => none
  | 0, x::xs => some (x,xs)
  | n+1, x::xs => (extractAt n xs).map (fun (v,rest) => (v,x::rest))

theorem extractSplit {A : Type} (above : List A) (x : A) (below : List A) :
    extractAt above.length (above ++ x::below) = some (x,above ++ below) := by
  induction above with
  | nil => rfl
  | cons a rest ih => simp [extractAt,ih]

def pickAt {A : Type} (n : Nat) (st : List A) : Option (List A) :=
  (extractAt n st).map (fun (x,_) => x::st)

def rollAt {A : Type} (n : Nat) (st : List A) : Option (List A) :=
  (extractAt n st).map (fun (x,rest) => x::rest)

-- The already prepared operands are a temporary prefix. The persistent
-- portion remains in descending allocation-ID order. Pending hints are
-- below it and cannot be selected by a valid live-slot distance.
theorem preparedPick {A : Type} (prepared above : List A)
    (x : A) (below pending : List A) :
    pickAt (above.length + prepared.length)
      (prepared ++ above ++ x::(below ++ pending)) =
      some (x::(prepared ++ above ++ x::(below ++ pending))) := by
  have h := extractSplit (prepared ++ above) x (below ++ pending)
  simp only [List.length_append] at h
  rw [Nat.add_comm] at h
  simp only [pickAt,h,Option.map_some]

theorem preparedRoll {A : Type} (prepared above : List A)
    (x : A) (below pending : List A) :
    rollAt (above.length + prepared.length)
      (prepared ++ above ++ x::(below ++ pending)) =
      some (x::(prepared ++ above ++ (below ++ pending))) := by
  have h := extractSplit (prepared ++ above) x (below ++ pending)
  simp only [List.length_append] at h
  rw [Nat.add_comm] at h
  simp only [rollAt,h,Option.map_some]

-- Equivalent mathematical rank for a live, unique slot in the source's
-- present-ID bitmap. The pinned Fenwick implementation itself is not
-- imported or verified here.
def countAbove (id : Nat) : List Nat → Nat
  | [] => 0
  | x::xs => (if id < x then 1 else 0) + countAbove id xs

private theorem countAboveAppend (id : Nat) (a b : List Nat) :
    countAbove id (a++b) = countAbove id a + countAbove id b := by
  induction a with
  | nil => simp [countAbove]
  | cons x rest ih => simp [countAbove,ih,Nat.add_assoc]

private theorem countAboveAll (id : Nat) (xs : List Nat)
    (h : ∀ x, x ∈ xs → id < x) : countAbove id xs = xs.length := by
  induction xs with
  | nil => rfl
  | cons x rest ih =>
    have hx := h x (by simp)
    have ht := ih (fun y hy => h y (List.mem_cons.mpr (Or.inr hy)))
    simp [countAbove,hx,ht,Nat.add_comm]

private theorem countAboveNone (id : Nat) (xs : List Nat)
    (h : ∀ x, x ∈ xs → x ≤ id) : countAbove id xs = 0 := by
  induction xs with
  | nil => rfl
  | cons x rest ih =>
    have hx : ¬ id < x := Nat.not_lt.mpr (h x (by simp))
    have ht := ih (fun y hy => h y (List.mem_cons.mpr (Or.inr hy)))
    simp [countAbove,hx,ht]

theorem rankMatchesPrefix (id : Nat) (above below : List Nat)
    (ha : ∀ x, x ∈ above → id < x)
    (hb : ∀ x, x ∈ below → x < id) :
    countAbove id (above ++ id::below) = above.length := by
  rw [countAboveAppend,countAboveAll id above ha]
  have hn := countAboveNone id below (fun x hx => Nat.le_of_lt (hb x hx))
  simp [countAbove,hn]

def Live (required base : List Nat) : Prop :=
  ∀ x, x ∈ required → x ∈ base

-- The source's last-use guard excludes later uses, repeated operands
-- still to be fetched, and declared outputs. Under that guard the
-- persistent removal cannot lose a required identifier.
theorem removalPreservesLive (required above below : List Nat) (id : Nat)
    (keep : Live required (above ++ id::below))
    (dead : id ∉ required) : Live required (above ++ below) := by
  intro x hx
  have hm := keep x hx
  cases List.mem_append.mp hm with
  | inl ha => exact List.mem_append.mpr (Or.inl ha)
  | inr h =>
    cases List.mem_cons.mp h with
    | inl eq => subst x; exact False.elim (dead hx)
    | inr hb => exact List.mem_append.mpr (Or.inr hb)

-- The first pending hint is at the physical bottom. This lemma models
-- only the abstract movement, with the remaining hints still beneath
-- the persistent entries.
theorem bottomHintMovement {A : Type} (above : List A) (hint : A) :
    rollAt above.length (above ++ [hint]) = some (hint::above) := by
  simp [rollAt,extractSplit above hint []]

def pushEach {A : Type} : List A → List A → List A
  | [], st => st
  | x::xs, st => pushEach xs (x::st)

theorem pushEachOrder {A : Type} (xs st : List A) :
    pushEach xs st = xs.reverse ++ st := by
  induction xs generalizing st with
  | nil => rfl
  | cons x rest ih => simp [pushEach,ih,List.reverse_cons,List.append_assoc]

-- In declared bottom-to-top output order, reverse collection into a
-- separate temporary stack places the first output on its top.
theorem reverseCollection {A : Type} (outputs saved : List A) :
    pushEach outputs.reverse saved = outputs ++ saved := by
  rw [pushEachOrder,List.reverse_reverse]

-- Reading exactly the collected prefix and pushing it onto an empty
-- main stack yields the declared outputs in top-first physical order.
theorem restorationOrder {A : Type} (outputs : List A) :
    pushEach outputs [] = outputs.reverse := by
  rw [pushEachOrder,List.append_nil]

end SpiralKLVM04

#print axioms SpiralKLVM04.extractSplit
#print axioms SpiralKLVM04.preparedPick
#print axioms SpiralKLVM04.preparedRoll
#print axioms SpiralKLVM04.rankMatchesPrefix
#print axioms SpiralKLVM04.removalPreservesLive
#print axioms SpiralKLVM04.bottomHintMovement
#print axioms SpiralKLVM04.pushEachOrder
#print axioms SpiralKLVM04.reverseCollection
#print axioms SpiralKLVM04.restorationOrder
