// GOLD-04: fixed public known-answer benchmark, educational reference only.
// Sources: RFC 9496 section 5.3; BP-WG/bips f0a434d Schnorr448SF.
// No signing, network, transaction or secret-key interface.
#include <gmpxx.h>
#include <openssl/sha.h>
#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <iostream>
#include <stdexcept>
#include <string>
#include <vector>
using Z = mpz_class;
using Bytes = std::vector<unsigned char>;
const Z p = (Z(1)<<448)-(Z(1)<<224)-1;
const Z q = (Z(1)<<446)-Z("13818066809895115352007386748515426880336692474882178609894547503885");
Z mod(Z x) { mpz_mod(x.get_mpz_t(),x.get_mpz_t(),p.get_mpz_t()); return x; }
Z powp(const Z& x,const Z& n) { Z z; mpz_powm(z.get_mpz_t(),x.get_mpz_t(),n.get_mpz_t(),p.get_mpz_t()); return z; }
Z even(Z x) { x=mod(x); if(mpz_odd_p(x.get_mpz_t())) x=p-x; return x; }
Z inv(const Z& x) { Z z; if(!mpz_invert(z.get_mpz_t(),x.get_mpz_t(),p.get_mpz_t())) throw std::runtime_error("inverse"); return z; }
Z little(const Bytes& b) { Z z; mpz_import(z.get_mpz_t(),b.size(),-1,1,0,0,b.data()); return z; }
Bytes hex(const std::string& s) { if(s.size()%2) throw std::runtime_error("hex length"); Bytes b; for(size_t i=0;i<s.size();i+=2)b.push_back(static_cast<unsigned char>(std::stoul(s.substr(i,2),nullptr,16))); return b; }
Bytes hash(const Bytes& b) { Bytes h(32); SHA256(b.data(),b.size(),h.data()); return h; }
void append(Bytes& a,const Bytes& b) { a.insert(a.end(),b.begin(),b.end()); }
void check(bool ok,const char* label) { if(!ok) throw std::runtime_error(label); }
struct Point { Z x,y,z; };
const Point identity{0,1,1};
bool eq(const Point& a,const Point& b) { return a.z!=0 && b.z!=0 && mod(a.x*b.y-a.y*b.x)==0; }
Point decode(const Bytes& b) {
    Z s=little(b); check(b.size()==56 && s<p && !mpz_odd_p(s.get_mpz_t()),"encoding");
    Z u=mod(1+s*s), v=mod(u*u+4*39081*s*s), t=mod(v*u*u);
    Z a=even(powp(t,(p-3)/4)); check(mod(t*a*a)==1,"ratio");
    static const Z c=even(powp(Z(39081),(p+1)/4));
    static const Z ci=inv(c);
    check(mod(c*c)==39081,"constant");
    Z x=mod(even(2*s*a*u*c)*a*v*ci), y=mod((1-s*s)*a*u);
    check(mod(x*x+y*y-1+39081*x*x*y*y)==0,"curve");
    return {x,y,1};
}
// Homogeneous projective Edwards addition (a=1); no per-add inversion.
Point add(const Point& a,const Point& b) {
    Z A=mod(a.z*b.z), B=mod(A*A), C=mod(a.x*b.x), D=mod(a.y*b.y);
    Z E=mod(-39081*C*D), F=mod(B-E), G=mod(B+E);
    Z X=mod(A*F*mod((a.x+a.y)*(b.x+b.y)-C-D));
    Z Y=mod(A*G*mod(D-C));
    Z V=mod(F*G); check(V!=0,"projective denominator");
    return {X,Y,V};
}
Point mul(Z n,Point a) { Point b=identity; while(n>0){if(mpz_odd_p(n.get_mpz_t()))b=add(b,a);a=add(a,a);n>>=1;}return b; }
struct Fixture { Bytes pk,m,sig; };
const Bytes generator=[](){Bytes b(28,0x66);b.insert(b.end(),28,0x33);return b;}();
const std::array<Fixture,2> fixtures{{
    {generator,Bytes(32,0),hex("e6f754bb37ff32c95428fe3eb5b18aba3c63cec1a9997c76b8cf3719c3c49611385e2cdc76760dbd02ae0187841ddba2b8faa1819c6c5960a49daa0a83e9382ade31e7d1ae3ed7e10c0854d9df5fd9bcb9056cfd0d30303d56e9ace610abd8c7f2c442d95acc5aad952e2595d68e5833")},
    {hex("00000000000000000000000000000000000000000000000000000000fdffffffffffffffffffffffffffffffffffffffffffffffffffffff"),hex("000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f"),hex("84f090700ecccac2083176f865cb5a06501b0128ebaa3ea71e67e3be856624abde580c1c30e4904225272b17c7c839b66b566026da75a6fb7c20b58f2b617154ed379ddd2a744c0d16f8ac52d88293cbb6c25de7cf2fda01c3e8435d63e99cda9cd21abae838b74fc3742813cd5c4826")}
}};
void verify_public_fixture(const Fixture& f) {
    check(f.pk.size()==56 && f.sig.size()==112 && f.m.size()==32,"fixture length");
    Bytes r(f.sig.begin(),f.sig.begin()+56), s(f.sig.begin()+56,f.sig.end());
    Point P=decode(f.pk),R=decode(r); Z S=little(s);
    check(!eq(P,identity)&&!eq(R,identity)&&S<q,"canonical fixture");
    const std::string tag="decaf448/schnorr/challenge";
    Bytes h=hash(Bytes(tag.begin(),tag.end())),base=h;
    append(base,h); append(base,r); append(base,f.pk); append(base,f.m);
    Bytes wide;
    for(unsigned char i=0;i<4;++i){Bytes input=base;input.push_back(i);append(wide,hash(input));}
    wide.resize(112); Z e=little(wide)%q;
    check(eq(mul(S,decode(generator)),add(R,mul(e,P))),"known-answer verification");
}
int main(){
    check(eq(mul(q,decode(generator)),identity),"group-order fixture");
    std::cout<<"{\"group_order_fixture\":true,\"public_signature_vectors\":2,\"samples_ns\":[";
    for(size_t i=0;i<fixtures.size();++i){
        verify_public_fixture(fixtures[i]);
        std::vector<long long> ts;
        for(int j=0;j<21;++j){auto t=std::chrono::steady_clock::now();verify_public_fixture(fixtures[i]);ts.push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count());}
        if(i)std::cout<<',';
        std::cout<<'['; for(size_t j=0;j<ts.size();++j){if(j)std::cout<<',';std::cout<<ts[j];}std::cout<<']';
    }
    std::cout<<"]}\n";
}
