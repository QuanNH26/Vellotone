/* LSP Plugins for Equalizer APO: a VST 2 front for the plug-ins of the LSP Plugins project (https://lsp-plug.in), without their
   windows, threads or shared memory, for use inside Windows Audio.

   LSP's own VST 2 file asks the host which of its plug-ins to start; Equalizer APO answers that question with its own name, so nothing
   starts. Here the settings say it, as text in ChunkData (base64):

     limiter_stereo;th=-1dB;at=1.5;rt=5

   first the plug-in's id, then its settings by their LSP names, in LSP's units; "dB" turns decibels into a factor.
   Without settings, or with an id that is not built in, the sound passes unchanged.

   This file: Copyright (C) 2026 QuanNH26, LGPL-3.0-or-later like LSP Plugins itself. */
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#include <lsp-plug.in/dsp/dsp.h>
#include <lsp-plug.in/lltl/parray.h>
#include <lsp-plug.in/plug-fw/meta/func.h>
#include <lsp-plug.in/plug-fw/plug.h>

using namespace lsp;

struct Effect;
typedef intptr_t (*Host)(Effect *, int32_t, int32_t, intptr_t, void *, float);
typedef void (*Process)(Effect *, float **, float **, int32_t);

/* AEffect of the VST 2 interface */
struct Effect {
    int32_t     magic;
    Host        dispatcher;
    Process     process;
    void      (*set_parameter)(Effect *, int32_t, float);
    float     (*get_parameter)(Effect *, int32_t);
    int32_t     programs, parameters, inputs, outputs, flags;
    intptr_t    reserved[2];
    int32_t     delay, qualities[2];
    float       ratio;
    void       *object, *user;
    int32_t     id, version;
    Process     process_replacing;
    void       *process_double;
    char        future[56];
};

enum { CLOSE = 1, SET_RATE = 10, ACTIVE = 12, GET_CHUNK = 23, SET_CHUNK = 24, CATEGORY = 35, EFFECT_NAME = 45, VENDOR = 47, PRODUCT = 48, VST_VERSION = 58 };

class Port: public plug::IPort {
    public:
        float       fValue;
        float      *pBuffer;

        explicit Port(const meta::port_t *m): IPort(m), fValue(m->start), pBuffer(NULL) {}
        virtual float value() override              { return fValue; }
        virtual void set_value(float v) override    { fValue = v; }
        virtual void *buffer() override             { return pBuffer; }
};

class Plugin: public plug::IWrapper {
    public:
        lltl::parray<plug::IPort>   vPorts;
        Port                       *vIn[2], *vOut[2];
        float                       vClean[2][1024];
        bool                        bUpdate;

        explicit Plugin(plug::Module *m): IWrapper(m, NULL), bUpdate(true) { vIn[0] = vIn[1] = vOut[0] = vOut[1] = NULL; }

        virtual ~Plugin() override {
            pPlugin->destroy();
            delete pPlugin;
            for (size_t i = 0; i < vPorts.size(); ++i) delete vPorts.uget(i);
            vPorts.flush();
        }

        virtual void request_settings_update() override { bUpdate = true; }

        bool init(char *settings, uint32_t rate) {
            size_t in = 0, out = 0;
            for (const meta::port_t *m = pPlugin->metadata()->ports; m->id != NULL; ++m) {
                Port *p = new Port(m);
                vPorts.add(p);
                if (meta::is_audio_in_port(m) && in < 2) vIn[in++] = p;
                if (meta::is_audio_out_port(m) && out < 2) vOut[out++] = p;
            }
            if (in != 2 || out != 2) return false;
            for (char *next = settings, *s; (s = next) != NULL; ) {
                next = strchr(s, ';');
                if (next != NULL) *next++ = 0;
                char *v = strchr(s, '=');
                if (v == NULL) continue;
                *v++ = 0;
                for (size_t i = 0; i < vPorts.size(); ++i) {
                    Port *p = static_cast<Port *>(vPorts.uget(i));
                    if (strcmp(p->id(), s) || !meta::is_control_port(p->metadata())) continue;
                    char *unit = v;
                    float x = strtof(v, &unit);
                    if (!strcmp(unit, "dB")) x = powf(10.0f, x / 20.0f);
                    p->fValue = meta::limit_value(p->metadata(), x);
                }
            }
            pPlugin->init(this, vPorts.array());
            pPlugin->set_sample_rate(rate);
            return true;
        }

        void run(float **in, float **out, size_t n) {
            if (bUpdate) { bUpdate = false; pPlugin->update_settings(); }
            for (size_t at = 0; at < n; ) {
                size_t k = lsp_min(n - at, size_t(1024));
                for (size_t c = 0; c < 2; ++c) {
                    dsp::limit2(vClean[c], &in[c][at], -1e6f, 1e6f, k);       // also turns "not a number" into silence
                    vIn[c]->pBuffer = vClean[c];
                    vOut[c]->pBuffer = &out[c][at];
                }
                pPlugin->process(k);
                for (size_t c = 0; c < 2; ++c) dsp::sanitize1(&out[c][at], k);
                at += k;
            }
        }
};

struct Instance { Effect effect; Plugin *plugin; uint32_t rate; char text[4096]; };

static void drop(Instance *me) { delete me->plugin; me->plugin = NULL; }

static void load(Instance *me, const char *text, size_t n) {
    drop(me);
    n = lsp_min(n, sizeof(me->text) - 1);
    memcpy(me->text, text, n);
    me->text[n] = 0;
    char copy[sizeof(me->text)];
    strcpy(copy, me->text);
    char *settings = strchr(copy, ';');
    if (settings != NULL) *settings++ = 0;
    for (plug::Factory *f = plug::Factory::root(); f != NULL; f = f->next())
        for (size_t i = 0; ; ++i) {
            const meta::plugin_t *m = f->enumerate(i);
            if (m == NULL) break;
            if (strcmp(m->uid, copy)) continue;
            plug::Module *module = f->create(m);
            if (module == NULL) return;
            Plugin *p = new Plugin(module);
            if (p->init(settings, me->rate)) me->plugin = p; else delete p;
            return;
        }
}

static intptr_t dispatcher(Effect *e, int32_t op, int32_t, intptr_t value, void *ptr, float opt) {
    Instance *me = static_cast<Instance *>(e->object);
    switch (op) {
        case CLOSE:         drop(me); free(me); return 1;
        case SET_RATE:      if (opt > 0) { me->rate = uint32_t(opt); if (me->plugin) { me->plugin->module()->set_sample_rate(me->rate); me->plugin->bUpdate = true; } } return 1;
        case ACTIVE:        if (me->plugin) me->plugin->module()->set_active(value != 0); return 1;
        case GET_CHUNK:     *static_cast<void **>(ptr) = me->text; return strlen(me->text);
        case SET_CHUNK:     if (ptr != NULL && value > 0) load(me, static_cast<const char *>(ptr), size_t(value)); return 1;
        case CATEGORY:      return 1;
        case EFFECT_NAME: case VENDOR: case PRODUCT: strcpy(static_cast<char *>(ptr), "LSP Plugins"); return 1;
        case VST_VERSION:   return 2400;
        default:            return 0;
    }
}

static void process(Effect *e, float **in, float **out, int32_t n) {
    Instance *me = static_cast<Instance *>(e->object);
    if (n <= 0) return;
    if (me->plugin == NULL) { for (int c = 0; c < 2; ++c) if (in[c] != out[c]) memmove(out[c], in[c], n * sizeof(float)); return; }
    dsp::context_t ctx;
    dsp::start(&ctx);
    me->plugin->run(in, out, n);
    dsp::finish(&ctx);
}

static void set_parameter(Effect *, int32_t, float) {}
static float get_parameter(Effect *, int32_t) { return 0; }

extern "C" __declspec(dllexport) Effect *VSTPluginMain(Host) {
    dsp::init();
    Instance *me = static_cast<Instance *>(calloc(1, sizeof(Instance)));
    if (me == NULL) return NULL;
    me->rate = 48000;
    Effect *e = &me->effect;
    e->magic = 0x56737450;                      // "VstP"
    e->dispatcher = dispatcher;
    e->process = e->process_replacing = process;
    e->set_parameter = set_parameter;
    e->get_parameter = get_parameter;
    e->programs = 1;
    e->inputs = e->outputs = 2;
    e->flags = 1 << 4 | 1 << 5;                 // can replace, settings are a chunk
    e->ratio = 1;
    e->object = me;
    e->id = 0x4C535045;                         // "LSPE"
    e->version = 1238;
    return e;
}
