# RMS node 2018/2006 rings table. Distances and radial widths in km.
# The apparent width tends to the optical point spread function below one pixel.
ring="""
    if(planet==7){
        float slope=dot(axis,ray);
        float hit=dot(axis,c)/(abs(slope)<1.e-7?1.e-7:slope);
        vec3 pos=(ray*hit-c)/R;
        float r=length(pos);
        // Plane-intersection derivative in km per output pixel at the ring.
        vec3 nRing=pos/max(r,.0001);
        vec3 tangent=nRing-axis*(dot(nRing,ray)/(abs(slope)>.00001?slope:.00001));
        float proj=1./max(1.,length(tangent.xy));
        float pxKm=pixelRad*proj/25362.;
        if(hit>0. && (hit<radDist || bodyAlpha<1.) && r>1.04 && r<4.30){
            const float a[13]=float[13](39600.,41838.,42234.,42571.,44718.,45661.,47176.,47627.,48300.,50024.,51149.,67300.,97700.);
            const float wd[13]=float[13](3500.,1.53,2.28,2.33,8.46,9.49,1.6,2.15,4.6,2.3,58.1,3800.,17000.);
            const float tau[13]=float[13](.0045,.3,.5,.3,.4,.3,.4,.3,.5,.1,1.2,.0000056,.0000085);
            float ringSignal=0.;
            for(int i=0;i<13;i++){
                float offset=abs(r*25362.-a[i])*pxKm;
                float w=wd[i]*pxKm;
                float sigma=sqrt(sqr(.54*scale)+sqr(.36*w));
                float integral=w/(2.5066*sigma);
                float coverage=(1.-exp(-tau[i]/max(.19,abs(slope))))*integral;
                float weight=exp(-.5*sqr(offset/sigma));
                // Integrate the thin ribbon, then map the narrow specular return to display.
                ringSignal+=min(.88,coverage)*weight*(wd[i]>100.?0.057:1.);
            }
            float shadow=dot(pos,light)<0.?smoothstep(.96,1.04,length(pos-light*dot(pos,light))):1.;
            float iceView=.73+.27*abs(dot(axis,light));
            vec3 ice=vec3(.56,.645,.674)*(.11+.89*shadow)*iceView;
            float blend=(1.-exp(-2.27*pow(max(0.,ringSignal),.465)))*smoothstep(1.5,27.,pixelRad/scale);
            if(blend>.0001){
                vec3 mixed=ice*blend+rgb*alpha*(1.-blend);
                alpha=blend+alpha*(1.-blend);
                rgb=mixed/max(.00001,alpha);
                if(blend>.78)radDist=hit;
            }
        }
    }
"""
