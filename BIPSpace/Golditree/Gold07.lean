import Lean

/- Abstract weight rounding and argument capacity; not consensus semantics. -/
namespace Golditree07

def vbytes (w : Nat) : Nat := (w + 3) / 4

theorem rounding_bounds (w d : Nat) :
    d / 4 ≤ vbytes (w + d) - vbytes w ∧
      vbytes (w + d) - vbytes w ≤ (d + 3) / 4 := by
  unfold vbytes
  omega

theorem rounding_multiple (w k : Nat) :
    vbytes (w + 4 * k) = vbytes w + k := by
  unfold vbytes
  omega

def totalBytes : List Nat → Nat
  | [] => 0
  | n :: ns => n + totalBytes ns

theorem list_capacity (xs : List Nat) (h : ∀ n ∈ xs, n ≤ 520) :
    totalBytes xs ≤ 520 * xs.length := by
  induction xs with
  | nil => simp [totalBytes]
  | cons n ns ih =>
    have hn : n ≤ 520 := h n (by simp)
    have hns : ∀ t ∈ ns, t ≤ 520 := by
      intro t ht
      exact h t (by simp [ht])
    have bound := ih hns
    simp only [totalBytes, List.length_cons, Nat.mul_add, Nat.mul_one]
    omega

theorem reserved_capacity (xs : List Nat) (k : Nat)
    (h : ∀ n ∈ xs, n ≤ 520) (hc : xs.length + k ≤ 1000) :
    totalBytes xs ≤ 520 * (1000 - k) := by
  have bound := list_capacity xs h
  omega

#print axioms rounding_bounds
#print axioms rounding_multiple
#print axioms list_capacity
#print axioms reserved_capacity

end Golditree07
