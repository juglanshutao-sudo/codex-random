#include <algorithm>
#include <array>
#include <cmath>
#include <limits>
#include <queue>
#include <set>
#include <vector>
using V = std::array<double,3>;
using F = std::array<int,3>;
using Q = std::array<double,10>;
static V sub(V a,V b){return {a[0]-b[0],a[1]-b[1],a[2]-b[2]};}
static V add(V a,V b){return {a[0]+b[0],a[1]+b[1],a[2]+b[2]};}
static V mul(V a,double x){return {x*a[0],x*a[1],x*a[2]};}
static double dot(V a,V b){return a[0]*b[0]+a[1]*b[1]+a[2]*b[2];}
static V cross(V a,V b){return {a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]};}
static V readv(const double* p,int i){return {p[i*3],p[i*3+1],p[i*3+2]};}
static F readf(const int* p,int i){return {p[i*3],p[i*3+1],p[i*3+2]};}

// Orthographic subpixel centers, larger camera-space z is nearer. Shared-edge
// depth ties are resolved by stable input face order.
extern "C" void raster(const double* p,const int* faces,int nf,int side,int* owner){
    std::vector<double> depth(side*side,-std::numeric_limits<double>::infinity());
    std::fill(owner,owner+side*side,-1);
    for(int i=0;i<nf;++i){
        F f=readf(faces,i); V a=readv(p,f[0]), b=readv(p,f[1]), c=readv(p,f[2]);
        double den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1]);
        if(std::abs(den)<1e-12)continue;
        int xmin=std::max(0,(int)std::ceil(std::min({a[0],b[0],c[0]})-.5));
        int xmax=std::min(side-1,(int)std::floor(std::max({a[0],b[0],c[0]})-.5));
        int ymin=std::max(0,(int)std::ceil(std::min({a[1],b[1],c[1]})-.5));
        int ymax=std::min(side-1,(int)std::floor(std::max({a[1],b[1],c[1]})-.5));
        for(int y=ymin;y<=ymax;++y)for(int x=xmin;x<=xmax;++x){
            double px=x+.5-c[0],py=y+.5-c[1];
            double u=((b[1]-c[1])*px+(c[0]-b[0])*py)/den;
            double v=((c[1]-a[1])*px+(a[0]-c[0])*py)/den, w=1-u-v;
            if(std::min({u,v,w}) < -1e-11)continue;
            int j=y*side+x; double z=u*a[2]+v*b[2]+w*c[2];
            if(z>depth[j]+1e-12){depth[j]=z;owner[j]=i;}
        }
    }
}

struct Candidate {
    double cost;
    int keep, drop, generationA, generationB;
    bool operator<(const Candidate& b) const{
        if(cost!=b.cost)return cost>b.cost;
        if(keep!=b.keep)return keep>b.keep;
        return drop>b.drop;
    }
};

extern "C" int reduce_mesh(const double* coords,int nv,const int* in,int nf,
                           const unsigned char* locks,int target,int* out){
    std::vector<V> p(nv); std::vector<F> faces(nf);
    std::vector<Q> quad(nv,Q{}); std::vector<std::set<int>> incident(nv);
    std::vector<int> generation(nv,0);
    for(int i=0;i<nv;++i)p[i]=readv(coords,i);
    for(int i=0;i<nf;++i){
        F f=faces[i]=readf(in,i);
        V n=cross(sub(p[f[1]],p[f[0]]),sub(p[f[2]],p[f[0]]));
        double area2=std::sqrt(dot(n,n)); n=mul(n,1/area2);
        double plane[]={n[0],n[1],n[2],-dot(n,p[f[0]])};
        for(int j:f){
            incident[j].insert(i);
            for(int a=0,k=0;a<4;++a)for(int b=a;b<4;++b)
                quad[j][k++]+=area2*plane[a]*plane[b];
        }
    }
    std::priority_queue<Candidate> queue;
    auto propose=[&](int a,int b){
        if(a>b)std::swap(a,b);
        if(locks[a]&&locks[b])return;
        auto evaluate=[&](int vertex){
            double x[]={p[vertex][0],p[vertex][1],p[vertex][2],1}, e=0;
            for(int i=0,k=0;i<4;++i)for(int j=i;j<4;++j,++k)
                e+=(i==j?1:2)*x[i]*x[j]*(quad[a][k]+quad[b][k]);
            return std::max(0.,e);
        };
        double ea=evaluate(a), eb=evaluate(b);
        if(locks[b]||(!locks[a]&&eb<ea))std::swap(a,b),std::swap(ea,eb);
        queue.push({ea,a,b,generation[a],generation[b]});
    };
    auto neighbours=[&](int a){
        std::set<int> r;
        for(int i:incident[a])for(int v:faces[i])if(v!=a)r.insert(v);
        return r;
    };
    for(int a=0;a<nv;++a)for(int b:neighbours(a))if(a<b)propose(a,b);
    int count=nf;
    while(count>target&&!queue.empty()){
        auto e=queue.top();queue.pop(); int a=e.keep,b=e.drop;
        if(generation[a]!=e.generationA||generation[b]!=e.generationB)continue;
        auto na=neighbours(a),nb=neighbours(b);
        if(!na.count(b))continue;
        int common=0;for(int v:nb)common+=na.count(v);
        if(common!=2)continue;
        // The last tetrahedron of a component would otherwise fold to a doubled face.
        if(na.size()==3 && nb.size()==3)continue;
        bool ok=true;
        for(int i:incident[b]){
            F f=faces[i],g=f;
            if(std::find(f.begin(),f.end(),a)!=f.end())continue;
            for(int &j:g)if(j==b)j=a;
            auto normal=[&](F t){return cross(sub(p[t[1]],p[t[0]]),sub(p[t[2]],p[t[0]]));};
            V n=normal(f),m=normal(g);
            if(dot(m,m)<1e-24||dot(n,m)<=1e-7*std::sqrt(dot(n,n)*dot(m,m))){ok=false;break;}
        }
        if(!ok)continue;
        std::vector<int> old(incident[b].begin(),incident[b].end());
        for(int i:old){
            F f=faces[i];for(int j:f)incident[j].erase(i);
            if(std::find(f.begin(),f.end(),a)!=f.end()){faces[i]={-1,-1,-1};--count;continue;}
            for(int &j:f)if(j==b)j=a;
            faces[i]=f;for(int j:f)incident[j].insert(i);
        }
        for(int k=0;k<10;++k)quad[a][k]+=quad[b][k];
        ++generation[a];++generation[b];
        for(int v:neighbours(a))propose(a,v);
    }
    int n=0;for(F f:faces)if(f[0]>=0){for(int x:f)out[n++]=x;}
    return n/3;
}

// Closest point on a triangle, Voronoi-region test from Real-Time Collision Detection.
static double triangle_distance2(V p,V a,V b,V c){
    V ab=sub(b,a),ac=sub(c,a),ap=sub(p,a);double d1=dot(ab,ap), d2=dot(ac,ap);
    auto norm=[](V v){return dot(v,v);};
    if(d1<=0&&d2<=0)return norm(ap);
    V bp=sub(p,b);double d3=dot(ab,bp),d4=dot(ac,bp);
    if(d3>=0&&d4<=d3)return norm(bp);
    double vc=d1*d4-d3*d2;
    if(vc<=0&&d1>=0&&d3<=0)return norm(sub(ap,mul(ab,d1/(d1-d3))));
    V cp=sub(p,c);double d5=dot(ab,cp),d6=dot(ac,cp);
    if(d6>=0&&d5<=d6)return norm(cp);
    double vb=d5*d2-d1*d6;
    if(vb<=0&&d2>=0&&d6<=0)return norm(sub(ap,mul(ac,d2/(d2-d6))));
    double va=d3*d6-d5*d4;
    if(va<=0&&(d4-d3)>=0&&(d5-d6)>=0)
        return norm(sub(bp,mul(sub(c,b),(d4-d3)/((d4-d3)+(d5-d6)))));
    V n=cross(ab,ac);double d=dot(ap,n);return d*d/dot(n,n);
}

extern "C" void surface(const double* p,const int* f,int nf,const double* samples,int n,double* output){
    struct Triangle{V a,b,c,lo,hi;};
    std::vector<Triangle> t(nf);
    for(int i=0;i<nf;++i){
        F face=readf(f,i);auto &v=t[i];v.a=readv(p,face[0]);v.b=readv(p,face[1]);v.c=readv(p,face[2]);
        for(int k=0;k<3;++k){v.lo[k]=std::min({v.a[k],v.b[k],v.c[k]});v.hi[k]=std::max({v.a[k],v.b[k],v.c[k]});}
    }
    for(int i=0;i<n;++i){
        V x=readv(samples,i);double best=std::numeric_limits<double>::infinity();
        for(auto &v:t){
            double lower=0;
            for(int k=0;k<3;++k){double s=std::max({0.,v.lo[k]-x[k],x[k]-v.hi[k]});lower+=s*s;}
            if(lower<best)best=std::min(best,triangle_distance2(x,v.a,v.b,v.c));
        }
        output[i]=std::sqrt(best);
    }
}
