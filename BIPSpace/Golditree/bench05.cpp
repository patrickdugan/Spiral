// GOLD-05: benchmark only the fixed positive public BIP340 and Schnorr448 fixtures.
// Reuse the exact GOLD-04 Decaf448 implementation; no signing or live integration.
#define main gold04_reference_main
#include "public_bench04.cpp"
#undef main
#include <openssl/ec.h>
#include <openssl/obj_mac.h>
#include <memory>

namespace k1 {
const Z prime = (Z(1)<<256)-(Z(1)<<32)-977;
const Z order("FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFFEBAAEDCE6AF48A03BBFD25E8CD0364141",16);
const Point g{Z("79BE667EF9DCBBAC55A06295CE870B07029BFCDB2DCE28D959F2815B16F81798",16),Z("483ADA7726A3C4655DA4FBFC0E1108A8FD17B448A68554199C47D08FFB10D4B8",16),1};
const Point zero{0,1,0};
Z m(Z x){mpz_mod(x.get_mpz_t(),x.get_mpz_t(),prime.get_mpz_t());return x;}
Z big(const Bytes& b){Z x;mpz_import(x.get_mpz_t(),b.size(),1,1,0,0,b.data());return x;}
Point lift(const Bytes& b){
    Z x=big(b), t=m(x*x*x+7), y, exp=(prime+1)/4;
    check(b.size()==32 && x<prime,"BIP340 x range");
    mpz_powm(y.get_mpz_t(),t.get_mpz_t(),exp.get_mpz_t(),prime.get_mpz_t());
    check(m(y*y)==t,"BIP340 lift");if(mpz_odd_p(y.get_mpz_t()))y=prime-y;
    return {x,y,1};
}
Point twice(const Point& a){
    if(a.z==0 || a.y==0)return zero;
    Z yy=m(a.y*a.y), u=m(4*a.x*yy), v=m(3*a.x*a.x), x=m(v*v-2*u);
    return {x,m(v*(u-x)-8*yy*yy),m(2*a.y*a.z)};
}
Point plus(const Point& a,const Point& b){
    if(a.z==0)return b;
    if(b.z==0)return a;
    Z aa=m(a.z*a.z), bb=m(b.z*b.z), u=m(a.x*bb), v=m(b.x*aa), s=m(a.y*b.z*bb), t=m(b.y*a.z*aa);
    Z h=m(v-u), r=m(t-s);
    if(h==0)return r==0?twice(a):zero;
    Z hh=m(h*h), hhh=m(h*hh), uh=m(u*hh), x=m(r*r-hhh-2*uh);
    return {x,m(r*(uh-x)-s*hhh),m(h*a.z*b.z)};
}
Point scale(Z n,Point a){Point b=zero;while(n>0){if(mpz_odd_p(n.get_mpz_t()))b=plus(b,a);a=twice(a);n>>=1;}return b;}
bool equal(const Point& a,const Point& b){
    if(a.z==0 || b.z==0)return a.z==0 && b.z==0;
    Z aa=m(a.z*a.z),bb=m(b.z*b.z);
    return m(a.x*bb-b.x*aa)==0 && m(a.y*b.z*bb-b.y*a.z*aa)==0;
}
// BIP340 test-vectors.csv rows 0 and 1, no private inputs.
const std::array<Fixture,2> cases{{
    {hex("F9308A019258C31049344F85F89D5229B531C845836F99B08601F113BCE036F9"),Bytes(32,0),hex("E907831F80848D1069A5371B402410364BDF1C5F8307B0084C55F1CE2DCA821525F66A4A85EA8B71E482A74F382D2CE5EBEEE8FDB2172F477DF4900D310536C0")},
    {hex("DFF1D77F2A671C5F36183726DB2341BE58FEAE1DA2DECED843240F7B502BA659"),hex("243F6A8885A308D313198A2E03707344A4093822299F31D0082EFA98EC4E6C89"),hex("6896BD60EEAE296DB48A229FF71DFE071BDE413E6D43F917DC8DCF8C78DE33418906D11AC976ABCCB20B091292BFF4EA897EFCB639EA871CFA95F6DE339E4B0A")}
}};
Bytes challenge(const Fixture& f){
    const std::string tag="BIP0340/challenge";Bytes h=hash(Bytes(tag.begin(),tag.end())),b=h;
    append(b,h);append(b,Bytes(f.sig.begin(),f.sig.begin()+32));append(b,f.pk);append(b,f.m);return hash(b);
}
void gmp_fixture(const Fixture& f){
    Point P=lift(f.pk),R=lift(Bytes(f.sig.begin(),f.sig.begin()+32));
    Z s=big(Bytes(f.sig.begin()+32,f.sig.end())),e=big(challenge(f))%order;
    check(s<order && equal(scale(s,g),plus(R,scale(e,P))),"GMP BIP340 known answer");
}
// Contextual baseline using OpenSSL's named-curve multiplication backend.
// The group and context are reused; per-fixture parsing and hashing are timed.
struct OpenSSLBench {
    std::unique_ptr<EC_GROUP,decltype(&EC_GROUP_free)> group{EC_GROUP_new_by_curve_name(NID_secp256k1),EC_GROUP_free};
    std::unique_ptr<BN_CTX,decltype(&BN_CTX_free)> ctx{BN_CTX_new(),BN_CTX_free};
    void fixture(const Fixture& f){
        check(bool(group)&&bool(ctx),"openssl context");
        auto point=[&](){return std::unique_ptr<EC_POINT,decltype(&EC_POINT_free)>(EC_POINT_new(group.get()),EC_POINT_free);};
        auto bn=[](const Bytes& x){return std::unique_ptr<BIGNUM,decltype(&BN_free)>(BN_bin2bn(x.data(),int(x.size()),nullptr),BN_free);};
        auto P=point(),R=point(),got=point();auto px=bn(f.pk),rx=bn(Bytes(f.sig.begin(),f.sig.begin()+32)),s=bn(Bytes(f.sig.begin()+32,f.sig.end())),e=bn(challenge(f));
        const BIGNUM* n=EC_GROUP_get0_order(group.get());
        check(P&&R&&got&&px&&rx&&s&&e&&n,"allocation");
        check(BN_cmp(s.get(),n)<0 && EC_POINT_set_compressed_coordinates(group.get(),P.get(),px.get(),0,ctx.get())==1 && EC_POINT_set_compressed_coordinates(group.get(),R.get(),rx.get(),0,ctx.get())==1,"openssl parse");
        check(BN_nnmod(e.get(),e.get(),n,ctx.get())==1 && BN_sub(e.get(),n,e.get())==1,"openssl scalar");
        check(EC_POINT_mul(group.get(),got.get(),s.get(),P.get(),e.get(),ctx.get())==1 && EC_POINT_cmp(group.get(),got.get(),R.get(),ctx.get())==0,"openssl BIP340 known answer");
    }
};
}
int main(){
    check(k1::equal(k1::scale(k1::order,k1::g),k1::zero),"k1 group-order fixture");
    check(eq(mul(q,decode(generator)),identity),"448 group-order fixture");
    k1::OpenSSLBench ssl;
    std::array<std::array<std::vector<long long>,3>,2> times;
    auto run=[&](int i,int j){if(j==0)k1::gmp_fixture(k1::cases[i]);else if(j==1)verify_public_fixture(fixtures[i]);else ssl.fixture(k1::cases[i]);};
    for(int i=0;i<2;++i)for(int j=0;j<3;++j)run(i,j);
    for(int n=0;n<31;++n)for(int a=0;a<2;++a){int i=(a+n)%2;for(int b=0;b<3;++b){int j=(b+n)%3;auto t=std::chrono::steady_clock::now();run(i,j);times[i][j].push_back(std::chrono::duration_cast<std::chrono::nanoseconds>(std::chrono::steady_clock::now()-t).count());}}
    std::cout<<"{\"methods\":[\"gmp_k1\",\"gmp_448\",\"openssl_k1\"],\"positive_fixture_pairs\":2,\"group_order_fixtures\":2,\"repetitions\":31,\"samples_ns\":[";
    for(int i=0;i<2;++i){if(i)std::cout<<',';std::cout<<'[';for(int j=0;j<3;++j){if(j)std::cout<<',';std::cout<<'[';for(size_t k=0;k<times[i][j].size();++k){if(k)std::cout<<',';std::cout<<times[i][j][k];}std::cout<<']';}std::cout<<']';}std::cout<<"]}\n";
}
