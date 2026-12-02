// Original deterministic candidate exploration; recovered from prior source.
#include <algorithm>
#include <array>
#include <fstream>
#include <iostream>
#include <random>
#include <vector>
using namespace std;
const int D[6][3]={{1,0,0},{-1,0,0},{0,1,0},{0,-1,0},{0,0,1},{0,0,-1}};
int main(int argc,char**argv){
 int n=argc>1?stoi(argv[1]):4,k=argc>2?stoi(argv[2]):4,limit=argc>3?stoi(argv[3]):200000;
 if(n<2||n>8||k<2||k>8||limit<1)return 2;
 mt19937 rng(15012026);int N=n*n*n,groupFound=0,keyFound=0;
 vector<array<int,3>>c;vector<vector<int>>adj(N);
 for(int x=0;x<n;x++)for(int y=0;y<n;y++)for(int z=0;z<n;z++)c.push_back({x,y,z});
 for(int i=0;i<N;i++)for(auto&d:D){int x=c[i][0]+d[0],y=c[i][1]+d[1],z=c[i][2]+d[2];if(x>=0&&x<n&&y>=0&&y<n&&z>=0&&z<n)adj[i].push_back(x*n*n+y*n+z);}
 for(int trial=0;trial<limit;trial++){
  vector<int>a(N,-1),order(N),sizes(k);for(int i=0;i<N;i++)order[i]=i;shuffle(order.begin(),order.end(),rng);vector<pair<int,int>>front;
  for(int p=0;p<k;p++){a[order[p]]=p;sizes[p]++;for(int j:adj[order[p]])front.push_back({j,p});}
  while(!front.empty()){int r=rng()%front.size();auto[v,p]=front[r];front[r]=front.back();front.pop_back();if(a[v]>=0)continue;a[v]=p;sizes[p]++;for(int j:adj[v])if(a[j]<0)front.push_back({j,p});}
  if(*min_element(sizes.begin(),sizes.end())<4)continue;
  int block[6][8]={};
  for(int i=0;i<N;i++)for(int di=0;di<6;di++){auto&d=D[di];int x=c[i][0]+d[0],y=c[i][1]+d[1],z=c[i][2]+d[2];if(x>=0&&x<n&&y>=0&&y<n&&z>=0&&z<n){int b=a[x*n*n+y*n+z];if(b!=a[i])block[di][a[i]]|=1<<b;}}
  int freeSingles=0;vector<pair<int,int>>moves;
  for(int mask=1;mask<(1<<k)-1;mask++)for(int di=0;di<6;di++){bool ok=true;for(int p=0;p<k;p++)if(mask>>p&1)if(block[di][p]&~mask)ok=false;if(ok){moves.push_back({mask,di});if(__builtin_popcount((unsigned)mask)==1)freeSingles|=mask;}}
  bool g=freeSingles==0&&!moves.empty();bool key=__builtin_popcount((unsigned)freeSingles)==1;
  if(key)for(auto[m,d]:moves)if(m!=freeSingles&&m!=(((1<<k)-1)^freeSingles))key=false;
  if((g&&groupFound<12)||(key&&keyFound<4)){
   string kind=g?"group":"key";int idx=g?groupFound++:keyFound++;string f="evidence/candidate-"+to_string(n)+"-"+kind+"-"+to_string(idx)+".json";ofstream o(f);
   o<<"{\"trial\":"<<trial<<",\"seed\":15012026,\"size\":"<<n<<",\"pieces\":{";
   for(int p=0;p<k;p++){if(p)o<<",";o<<"\""<<char('A'+p)<<"\":[";bool first=true;for(int i=0;i<N;i++)if(a[i]==p){if(!first)o<<",";first=false;o<<"["<<c[i][0]<<","<<c[i][1]<<","<<c[i][2]<<"]";}o<<"]";}
   o<<"},\"initial_moves\":[";bool first=true;for(auto[m,d]:moves){if(!first)o<<",";first=false;o<<"["<<m<<","<<d<<"]";}o<<"]}\n";
   cout<<kind<<" trial="<<trial<<" file="<<f<<"\n";
  }
  if(groupFound>=12&&keyFound>=4){cout<<"stop trial="<<trial<<"\n";return 0;}
 }
 cout<<"limit="<<limit<<" group="<<groupFound<<" key="<<keyFound<<"\n";
}
