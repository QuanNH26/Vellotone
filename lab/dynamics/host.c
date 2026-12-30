// host.exe in.f32 out.f32 fs block chain.txt   chain.txt lines: dllpath<TAB>chunk
#include <windows.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef struct AEffect AEffect;
typedef intptr_t (*Disp)(AEffect*,int32_t,int32_t,intptr_t,void*,float);
typedef void (*Proc)(AEffect*,float**,float**,int32_t);
struct AEffect{int32_t magic;Disp dispatcher;Proc process;void*sp;void*gp;int32_t np,npar,ni,no,flags;intptr_t r1,r2;int32_t delay,rq,oq;float ior;void*object;void*user;int32_t uid,ver;Proc pr;void*pdr;char f[56];};
static float gsr;static int gbs;
static intptr_t master(AEffect*e,int32_t op,int32_t i,intptr_t v,void*p,float o){if(op==1)return 2400;if(op==16)return (intptr_t)gsr;if(op==17)return gbs;return 0;}
typedef AEffect*(*Main)(void*);
int main(int c,char**v){FILE*f=fopen(v[1],"rb");fseek(f,0,2);long n=ftell(f)/8;rewind(f);float*x=malloc(n*8);fread(x,8,n,f);fclose(f);
 gsr=atof(v[3]);gbs=atoi(v[4]);AEffect*fx[16];int k=0;FILE*g=fopen(v[5],"r");static char l[8192];
 while(fgets(l,sizeof l,g)){char*t=strchr(l,'\t');if(!t)continue;*t++=0;t[strcspn(t,"\r\n")]=0;HMODULE h=LoadLibraryA(l);if(!h){printf("no %s\n",l);return 1;}
  Main m=(Main)GetProcAddress(h,"VSTPluginMain");AEffect*e=m(master);e->dispatcher(e,0,0,0,0,0);e->dispatcher(e,10,0,0,0,gsr);e->dispatcher(e,11,0,gbs,0,0);
  e->dispatcher(e,24,0,strlen(t),t,0);e->dispatcher(e,12,0,1,0,0);fx[k++]=e;printf("%d delay %d\n",k,e->delay);}
 int B=gbs;float a[2][8192],b[2][8192];
 for(long i=0;i<n;i+=B){int m=n-i<B?n-i:B;for(int j=0;j<m;j++){a[0][j]=x[2*(i+j)];a[1][j]=x[2*(i+j)+1];}
  for(int q=0;q<k;q++){float*pi[2]={a[0],a[1]},*po[2]={b[0],b[1]};fx[q]->pr(fx[q],pi,po,m);memcpy(a,b,sizeof a);}
  for(int j=0;j<m;j++){x[2*(i+j)]=a[0][j];x[2*(i+j)+1]=a[1][j];}}
 f=fopen(v[2],"wb");fwrite(x,8,n,f);fclose(f);return 0;}
