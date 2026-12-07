import M31Addition

namespace SpiralKLVM10
open SpiralKLVM05

-- Integer polynomial coefficients, independently computed by the
-- ordinary arithmetic convolution. No bytecode semantics here.
def raw (c0 c1 c2 c3 c4 c5 c6 : Int) : Int :=
  c0 + 256*c1 + 65536*c2 + 16777216*c3 +
  4294967296*c4 + 1099511627776*c5 + 281474976710656*c6

def folded (c0 c1 c2 c3 c4 c5 c6 : Int) : Int :=
  (c0+2*c4) + 256*(c1+2*c5) + 65536*(c2+2*c6) + 16777216*c3

theorem foldExact (c0 c1 c2 c3 c4 c5 c6 : Int) :
    raw c0 c1 c2 c3 c4 c5 c6 =
      folded c0 c1 c2 c3 c4 c5 c6 +
      modulus*(2*c4+512*c5+131072*c6) := by
  unfold raw folded modulus
  omega

def packed (c0 c1 c2 c3 : Int) : Int :=
  c0+256*c1+65536*c2+16777216*c3

def reduction (c0 c1 c2 c3 q : Int) : Int :=
  (((c3-128*q)*256+c2)*256+c1)*256+c0+q

theorem reductionExact (c0 c1 c2 c3 q : Int) :
    reduction c0 c1 c2 c3 q = packed c0 c1 c2 c3 - q*modulus := by
  unfold reduction packed modulus
  omega

theorem canonicalReduction (c0 c1 c2 c3 q : Int)
    (h : canonical (reduction c0 c1 c2 c3 q)) :
    reduction c0 c1 c2 c3 q = packed c0 c1 c2 c3 % modulus := by
  have he := reductionExact c0 c1 c2 c3 q
  unfold canonical at h
  simp only [modulus] at *
  omega

theorem uniqueCanonicalReduction (c0 c1 c2 c3 q1 q2 : Int)
    (h1 : canonical (reduction c0 c1 c2 c3 q1))
    (h2 : canonical (reduction c0 c1 c2 c3 q2)) :
    reduction c0 c1 c2 c3 q1 = reduction c0 c1 c2 c3 q2 := by
  rw [canonicalReduction c0 c1 c2 c3 q1 h1,
      canonicalReduction c0 c1 c2 c3 q2 h2]

theorem foldedReduction (c0 c1 c2 c3 c4 c5 c6 q : Int)
    (h : canonical (reduction (c0+2*c4) (c1+2*c5) (c2+2*c6) c3 q)) :
    reduction (c0+2*c4) (c1+2*c5) (c2+2*c6) c3 q =
      raw c0 c1 c2 c3 c4 c5 c6 % modulus := by
  have hf := foldExact c0 c1 c2 c3 c4 c5 c6
  have hr := reductionExact (c0+2*c4) (c1+2*c5) (c2+2*c6) c3 q
  unfold canonical at h
  unfold folded at hf
  unfold packed at hr
  simp only [modulus] at *
  omega

-- Source table entries are ordinary integer floor-squares. Its finite
-- index/lookup implementation is checked separately on the byte domain.
def entry (i : Nat) : Nat := i*i/4

theorem tableMax (i : Nat) (h : i ≤ 512) : entry i ≤ 65536 := by
  have hm := Nat.mul_le_mul h h
  unfold entry
  omega

end SpiralKLVM10

#print axioms SpiralKLVM10.foldExact
#print axioms SpiralKLVM10.reductionExact
#print axioms SpiralKLVM10.canonicalReduction
#print axioms SpiralKLVM10.uniqueCanonicalReduction
#print axioms SpiralKLVM10.foldedReduction
#print axioms SpiralKLVM10.tableMax
