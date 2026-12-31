#include <cairo.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <math.h>
enum { W=736,H=272,X=42,B=652,Y=224,HILO=8 };
static int width=W,height=H,srcw,srch;
#if defined(RENDER) || defined(PREVIEW)
static void box(cairo_t *c,double x,double y,double w,double h,double r){
 cairo_new_sub_path(c);
 cairo_arc(c,x+w-r,y+r,r,-M_PI/2,0);
 cairo_arc(c,x+w-r,y+h-r,r,0,M_PI/2);
 cairo_arc(c,x+r,y+h-r,r,M_PI/2,M_PI);
 cairo_arc(c,x+r,y+r,r,M_PI,3*M_PI/2);
 cairo_close_path(c);
}
static void label(cairo_t *c,const char *s,int y,int size,int bold){
 cairo_select_font_face(c,bold<0?"P052":"Nimbus Sans",0,bold>0);
 cairo_text_extents_t e;
 do{cairo_set_font_size(c,size--);cairo_text_extents(c,s,&e);}while(e.width>B-4&&size>10);
 cairo_move_to(c,round((W-e.width)/2-e.x_bearing),y);
 cairo_show_text(c,s);
}

static cairo_surface_t *panel(const char *title,double ratio){
 cairo_surface_t *sf=cairo_image_surface_create(CAIRO_FORMAT_ARGB32,width,height);
 cairo_t *c=cairo_create(sf);cairo_scale(c,width/(double)W,height/(double)H);
 box(c,3,3,W-6,H-6,14);
 cairo_set_source_rgb(c,.024,.082,.090);cairo_fill_preserve(c);
 cairo_set_line_width(c,1.6);cairo_set_source_rgb(c,.72,.57,.35);cairo_stroke(c);
 cairo_set_source_rgb(c,.961,.773,.471);label(c,"¿Cambiar de video?",52,26,1);
 cairo_set_source_rgb(c,1,.961,.875);
 char buf[512];snprintf(buf,sizeof buf,"%s",title);
 char *sep=strstr(buf," · ");
 if(sep){
  *sep=0;label(c,buf,91,24,0);label(c,sep+4,139,42,-1);
 }else label(c,buf,124,48,-1);
 cairo_set_source_rgb(c,1,.961,.875);
 label(c,"Escaneá la misma ficha para confirmar",189,28,0);
 box(c,X,Y,B,HILO,HILO/2);cairo_set_source_rgb(c,.24,.29,.28);cairo_fill(c);
 if(ratio>0){
  box(c,X,Y,B*ratio,HILO,fmin(HILO/2,B*ratio/2));
  cairo_set_source_rgb(c,.961,.773,.471);cairo_fill(c);
 }
 cairo_destroy(c);cairo_surface_flush(sf);return sf;
}
#endif
#include "ribera.h"
#ifdef RENDER
int main(int argc,char **argv){
 if(argc!=4||sscanf(argv[1],"%dx%d",&width,&height)!=2||width<100||height<40||width>2400||height>1200)return 1;
 cairo_surface_t *sf=panel(argv[3],0);
 if(cairo_surface_status(sf))return 2;
 unsigned char *data=cairo_image_surface_get_data(sf);
 for(int i=0;i<width*height*4;i+=4){unsigned char tmp=data[i];data[i]=data[i+2];data[i+2]=tmp;}
 double end=strtod(argv[2],NULL);
 fwrite(&end,8,1,stdout);
 fwrite(data,width*4,height,stdout);
 cairo_surface_destroy(sf);
 return ferror(stdout)?1:0;
}
#elif defined(PREVIEW)
int main(void){
 cairo_surface_t *s=panel("Prueba de cambio",.65);
 cairo_surface_write_to_png(s,"muestra.png");cairo_surface_destroy(s);return 0;
}
#else
#include <vlc_common.h>
#include <vlc_plugin.h>
#include <vlc_filter.h>
#include <vlc_subpicture.h>
struct filter_sys_t{
 Ribera ribera; double emit; const char *file; double last,deadline; cairo_surface_t *sf;
};
static double now(void){
 struct timespec t;clock_gettime(CLOCK_MONOTONIC,&t);return t.tv_sec+t.tv_nsec/1e9;
}
static subpicture_t *draw(filter_t *f,vlc_tick_t date){
 filter_sys_t *s=f->p_sys;
 double t=now();
 if(t-s->last<.085)return NULL;
 s->last=t;
 FILE *fp=fopen(s->file,"r");
 double end=0;
 if(fp && fread(&end,8,1,fp)!=1)end=0;
 int hud=end<0;
 if(!fp || fabs(end)<=t){
  if(fp)fclose(fp);
  if(!s->sf)return NULL;
  cairo_surface_destroy(s->sf);s->sf=NULL;s->deadline=0;
  msg_Info(f,"Fin de aviso");
  subpicture_t *clear=filter_NewSubpicture(f);
  if(clear){clear->i_start=date;clear->i_stop=date+50000;clear->b_ephemer=true;}
  return clear;
 }
 if(hud&&s->sf&&s->deadline==end&&t-s->emit<.22){fclose(fp);return NULL;}
 if(end!=s->deadline||!s->sf){
  if(s->sf)cairo_surface_destroy(s->sf);
  s->sf=NULL;
  if(hud){
   int pos,total,vol;
   char mode[128],title[768];
   if(fscanf(fp,"%d %d %d\n%127[^\n]\n%767[^\n]",&pos,&total,&vol,mode,title)!=5){fclose(fp);return NULL;}
   int origin=-1;
   if(fscanf(fp,"%d",&origin)!=1)origin=-1;
   s->sf=dibujar_ribera(&s->ribera,pos,total,vol,mode,title,origin);
   if(cairo_surface_status(s->sf)){cairo_surface_destroy(s->sf);s->sf=NULL;fclose(fp);return NULL;}
   if(s->deadline>=0)msg_Info(f,"Ribera %dx%d",s->ribera.w,s->ribera.h);
  }else{
  s->sf=cairo_image_surface_create(CAIRO_FORMAT_ARGB32,width,height);
  if(cairo_surface_status(s->sf)||fread(cairo_image_surface_get_data(s->sf),width*4,height,fp)!=(size_t)height){
   cairo_surface_destroy(s->sf);s->sf=NULL;fclose(fp);return NULL;
  }
  }
  s->deadline=end;
  if(!hud)msg_Info(f,"Ventana de confirmación activa");
 }
 fclose(fp);
 subpicture_t *sp=filter_NewSubpicture(f);
 if(!sp)return NULL;
 s->emit=t;
 int rw=hud?s->ribera.w:width,rh=hud?s->ribera.h:height;
 video_format_t fmt; video_format_Init(&fmt,VLC_CODEC_RGBA);
 fmt.i_width=fmt.i_visible_width=rw;fmt.i_height=fmt.i_visible_height=rh;
 fmt.i_sar_num=fmt.i_sar_den=1;
 subpicture_region_t *r=subpicture_region_New(&fmt);
 if(!r){subpicture_Delete(sp);return NULL;}
 sp->i_start=date;sp->i_stop=date+500000;sp->b_ephemer=true;sp->b_absolute=false;
 sp->i_original_picture_width=hud?s->ribera.vw:srcw;
 sp->i_original_picture_height=hud?s->ribera.vh:srch;
 sp->p_region=r;
 r->i_align=hud?(SUBPICTURE_ALIGN_BOTTOM|(s->ribera.mini?SUBPICTURE_ALIGN_RIGHT:0)):0;
 unsigned char *src=cairo_image_surface_get_data(s->sf);
 int stride=cairo_image_surface_get_stride(s->sf);
 for(int y=0;y<rh;y++){
  unsigned char *a=src+y*stride,*b=r->p_picture->p[0].p_pixels+y*r->p_picture->p[0].i_pitch;
  memcpy(b,a,rw*4);
 }
 if(hud)return sp;
 int len=(int)(B*width/W*fmin(1,(end-t)/8));
 int h=HILO*height/H; double radius=h/2.;
 for(int y=0;y<h;y++){
  unsigned char *b=r->p_picture->p[0].p_pixels+(Y*height/H+y)*r->p_picture->p[0].i_pitch+4*(X*width/W);
  int off=round(radius-sqrt(radius*radius-pow(y+.5-radius,2)));
  for(int x=off;x<len-off;x++){b[x*4]=245;b[x*4+1]=197;b[x*4+2]=120;}
 }
 return sp;
}
static int open_filter(vlc_object_t *o){
 filter_t *f=(filter_t*)o;
 const char *file=getenv("AVISO");if(!file)return VLC_EGENERIC;
 const char *dim=getenv("FICHAS_PIXELS");
 if(!dim||sscanf(dim,"%dx%dx%dx%d",&width,&height,&srcw,&srch)!=4||width<100||height<40||width>2400||height>1200)return VLC_EGENERIC;

 f->p_sys=calloc(1,sizeof(filter_sys_t));if(!f->p_sys)return VLC_ENOMEM;
 f->p_sys->file=file;f->pf_sub_source=draw;return VLC_SUCCESS;
}
static void close_filter(vlc_object_t *o){
 filter_sys_t *s=((filter_t*)o)->p_sys;if(s->sf)cairo_surface_destroy(s->sf);limpiar_ribera(&s->ribera);free(s);
}
vlc_module_begin()
 set_description("Confirmación de ficha")
 set_capability("sub source",0)
 set_callbacks(open_filter,close_filter)
vlc_module_end()
#endif
