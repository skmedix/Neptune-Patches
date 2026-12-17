#!/usr/bin/env python3
"""Pin the supported Discord build: writes DiscordBuild.kt and the version in bootstrap.js and README.md.

    python3 scripts/hbc/pin_build.py [bundle]          # default work/new/assets/index.android.bundle
    python3 scripts/hbc/pin_build.py --check [bundle]  # exit 1 if anything would change

The version comes from the header of discord.tiny (UpdateNames writes it), everything else from the bundle: its
SHA-256, the global function the prelude goes into, the string IDs the prelude and the privacy stubs use, and every
privacy target, found by source path and function name. A target that is missing, not unique, has an exception
handler or shares its body with another function stops the run: fix TARGETS below, never the generated file.
"""
import hashlib, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hbc import Bundle

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
OUT = os.path.join(ROOT, 'patches/src/main/kotlin/app/neptune/patches/DiscordBuild.kt')
TINY = os.path.join(ROOT, 'patches/src/main/resources/venus/discord.tiny')
BOOTSTRAP = os.path.join(ROOT, 'patches/src/main/resources/venus/bootstrap.js')
README = os.path.join(ROOT, 'README.md')
DEFAULT_BUNDLE = os.path.join(ROOT, 'work/new/assets/index.android.bundle')

# (where, function name, returns a Promise). `where` is a module source path (or its end), or "has:<string>" for
# a module without one, found by a string only it contains.
TARGETS = {
    'analytics': [
        ('MonitoringAgent.tsx', 'increment', False),
        ('MonitoringAgent.tsx', 'distribution', False),
        ('MonitoringAgent.tsx', '_flush', False),
        ('utils/AnalyticsUtils.tsx', 'track', True),
        ('../discord_common/js/packages/analytics-utils/AnalyticsUtils.tsx', 'track', True),
        ('AnalyticsTrackingStore.tsx', 'drainEventsQueue', True),
        ('AnalyticsTrackingStore.tsx', 'submitEventsImmediately', True),
        ('AnalyticsTrackingStore.tsx', 'flushQueuedEvents', True),
        ('AnalyticsTrackingStore.tsx', 'sendTelemetryEvent', True),
        ('AnalyticsTrackingStore.tsx', 'scheduleDrain', False),
        ('utils/AnalyticsUtils.tsx', 'startRecordingAnalyticsEvents', False),
        ('utils/AnalyticsUtils.tsx', 'addBreadcrumb', False),
        ('utils/AnalyticsUtils.tsx', 'expandEventProperties', False),
        ('utils/AnalyticsUtils.tsx', 'debugLogEvent', False),
        ('utils/AnalyticsUtils.tsx', 'trackNetworkAction', False),
        ('ImpressionStore.tsx', 'setCurrentImpression', False),
        ('ImpressionStore.tsx', 'cleanupImpression', False),
        ('ImpressionStore.tsx', 'setDebugTrackedData', False),
        ('ImpressionStore.tsx', 'getLocation', False),
        ('SessionHeartbeatScheduler.tsx', '_trackHeartbeat', False),
        ('Clickstream.tsx', 'isClickstreamEnabled', False),
        ('ClickstreamExperiment.tsx', 'clickstreamExperimentEnabled', False),
        ('useTrackImpression.tsx', 'trackImpression', False),
        # The hook's effects are anonymous closures created only inside it, so this stub covers them too.
        ('useTrackImpression.tsx', 'useTrackImpression', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchOpened', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchStarted', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchResultClicked', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchResultReturned', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchEmptyResult', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchEmptyMessageResult', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchClosed', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchIndexing', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchHistoryClicked', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSuggestedSearchClicked', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchFilterAdd', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchFilterRemove', False),
        ('modules/search/native/tracking/Tracking.tsx', 'trackSearchTabSelected', False),
        ('GatewaySocketAnalytics.tsx', 'logReadyPayloadReceived', False),
        ('GatewaySocketAnalytics.tsx', 'getReadyPayloadByteSizeAnalytics', False),
        ('GatewaySocketAnalytics.tsx', 'logGatewayConnected', False),
        ('GatewaySocketAnalytics.tsx', 'logResumeAnalytics', False),
        ('AutoAnalytics.tsx', 'componentDidMount', False),
        ('AutoAnalytics.tsx', 'componentDidUpdate', False),
        ('AutoAnalytics.tsx', '_trackWithMetadata', False),
        ('AppAnalyticsManager.tsx', '_initialize', False),
        ('AppAnalyticsManager.tsx', '_trackStartSpeaking', False),
        ('AppAnalyticsManager.tsx', '_trackStartListening', False),
    ],
    'telemetry': [
        ('libdiscoreExperiments.tsx', 'shouldCollectMetrics', False),
        ('websocketTelemetryHook.android.tsx', 'installWebsocketTelemetryHook', False),
        ('BaseTelemetryChannel.tsx', 'append', False),
        ('TelemetryRingNative.android.tsx', 'append', False),
        ('AppStartPerformance.tsx', 'isTracing', False),
        ('TelemetryRingLifecycle.tsx', '_initialize', False),
        ('ZoomedInTelemetry.tsx', 'shouldRun', False),
        ('ZoomedInAnalyticsExperiment.tsx', 'isZoomedExperimentEnabled', False),
        ('BaseTelemetryExportChannel.tsx', 'start', False),
        ('BaseTelemetryExportChannel.tsx', '_kick', True),
        ('TTIAnalyticsUtils.tsx', '_trackAppUIViewed', False),
        ('TTIAnalyticsUtils.tsx', 'trackAppOpened', False),
        ('TTIAnalyticsUtils.tsx', 'trackAppUIViewed', False),
        ('TTIAnalyticsUtils.tsx', 'trackAppLaunchCompleted', False),
        ('timeRequire.native.tsx', 'timeRequire', False),
        ('PerformanceAnalyticsActionCreators.tsx', 'ttiRecorded', False),
        ('ArtProfileAnalytics.android.tsx', 'trackAndroidArtProfileSnapshot', False),
        ('TouchEventAnalyticsManager.android.tsx', '_initialize', False),
        ('isJankScreenReportingEnabled.tsx', 'isJankScreenReportingEnabled', False),
        ('navigationTTIEnabled.tsx', 'isNavigationTTIEnabled', False),
        ('NavigationSpanTracker.tsx', 'beginNavigation', False),
        ('NavigationSpanTracker.tsx', 'recordComponentSpan', False),
        ('NavigationSpanTracker.tsx', 'recordLateComponentLayout', False),
        ('NavigationSpanTracker.tsx', 'flush', False),
        ('trackHttpRequest.tsx', 'trackHttpRequest', False),
        ('JankSessionManager.android.tsx', '_initialize', False),
        ('JankSessionManager.android.tsx', 'deliverPendingSessions', False),
        ('JankNavigationReporter.native.tsx', 'attach', False),
        ('JankNavigationReporter.native.tsx', 'handleDispatch', False),
        ('JankNavigationReporter.native.tsx', 'handleStateSettled', False),
        ('JankStatsManager.android.tsx', 'handleAppStateUpdate', False),
        ('JankStatsManager.android.tsx', 'handleConnectionOpenSupplemental', False),
        ('JankStatsManager.android.tsx', 'scheduleReport', False),
        ('JankStatsManager.android.tsx', 'sendReport', False),
        ('NavigationTTIDispatcherManager.tsx', 'handleChannelSelect', False),
        ('modules/libdiscore/timerUtils.tsx', 'flushDelayLogs', False),
        ('modules/libdiscore/timerUtils.tsx', 'onTimersDelayCallback', False),
        ('modules/libdiscore/timerUtils.tsx', 'setupLibdiscoreTimersMonitor', False),
    ],
    'crash': [
        # @sentry/core createTransport().send and @sentry/react-native NativeTransport.send, which
        # does this._buffer.add(() => NATIVE.sendEnvelope(...)).
        ('has:Sentry responded with status code ', 'send', True),
        ('has:sendEnvelope', 'send', True),
        ('SentryInitUtils.tsx', 'initSentry', False),
        ('addSentryBreadcrumb.native.tsx', 'addSentryBreadcrumb', False),
        ('SentryUtils.native.tsx', 'setUser', False),
        ('SentryUtils.native.tsx', 'clearUser', False),
        ('SentryUtils.native.tsx', 'setTags', False),
        ('SentryUtils.native.tsx', 'setExtra', False),
        ('SentryUtils.native.tsx', 'captureException', False),
        ('SentryUtils.native.tsx', 'captureCrash', False),
        ('SentryUtils.native.tsx', 'captureMessage', False),
        ('SentryUtils.native.tsx', 'addFeatureFlag', False),
        ('SentryUtils.native.tsx', 'addBreadcrumb', False),
        ('SentryUtils.native.tsx', 'getLastCrashReport', True),
        ('SentryInitUtils.tsx', 'trackCrash', False),
        ('AppCrashedFatalReport.android.tsx', 'init', False),
    ],
}


def tiny_version():
    header = {}
    with open(TINY, encoding='utf-8') as f:
        for line in f:
            if line.startswith('c\t'): break
            parts = line.strip().split('\t')
            if len(parts) == 2: header[parts[0]] = parts[1]
    return header['discord_release'], int(header['discord_version'])


def locate(B, where, name):
    h = B.h
    if where.startswith('has:'):
        mids = [m for m in B.find(where[4:], deep=True)]
    else:
        mids = [m for m, p in B.paths().items() if p == where or p.endswith('/' + where)]
    found = sorted({f for m in mids for f in B.tree(m) if h.fname(f) == name and h.func(f)["flags"] & 0xc8 == 0})
    if len(found) != 1:
        raise SystemExit(f"{where} {name}: {len(found)} functions found ({found[:5]}); make the entry in TARGETS more specific")
    return found[0]


def render(B, raw, version, code):
    h, b = B.h, B.h.b
    strings = {}
    wanted = {'join', 'eval', 'Promise', 'resolve', ''}
    for i in range(h.h['stringCount']):
        s = h.string(i)
        if s in wanted and s not in strings: strings[s] = i
    missing = wanted - strings.keys()
    if missing: raise SystemExit(f"strings missing from the bundle: {sorted(missing)}")
    f0 = h.func(0)
    if f0['flags'] & 8 or f0['frame'] < 4:
        raise SystemExit(f"global #0 can't take the prelude: flags 0x{f0['flags']:02x}, frame {f0['frame']}")

    # Hermes shares one body between functions with identical bytecode; a stub on a shared body would also replace
    # the other functions (#93), so every target must own its body.
    owners = {}
    for fid in range(h.h['functionCount']):
        o = h.func(fid)['offset']; owners[o] = owners.get(o, 0) + 1

    out = [
        f"// Generated by scripts/hbc/pin_build.py from Discord {version}. Don't edit: change TARGETS there and rerun it.",
        "package app.neptune.patches", "", "import app.venus.patches.HbcPrivacy.Target", "",
        "internal object DiscordBuild {",
        f'    const val VERSION = "{version}"',
        f"    const val VERSION_CODE = {code}",
        f'    const val BUNDLE_SHA256 = "{hashlib.sha256(raw).hexdigest()}"',
        f"    const val FUNCTION_COUNT = {h.h['functionCount']}",
        "    /** Global function #0, where the prelude goes. */",
        f"    const val GLOBAL_OFFSET = {f0['offset']}",
        f"    const val GLOBAL_SIZE = {f0['size']}",
        f'    const val GLOBAL_SHA256 = "{hashlib.sha256(b[f0["offset"]:f0["offset"] + f0["size"]]).hexdigest()}"',
        "    /** String table IDs. */",
        f"    const val JOIN_ID = {strings['join']}",
        f"    const val EVAL_ID = {strings['eval']}",
        f"    const val PROMISE_ID = {strings['Promise']}",
        f"    const val RESOLVE_ID = {strings['resolve']}",
        f"    const val EMPTY_STRING_ID = {strings['']}",
    ]
    for group, targets in TARGETS.items():
        out += ["", f"    val {group} = listOf("]
        for where, name, promise in targets:
            i = locate(B, where, name)
            f = h.func(i)
            if f['flags'] & 0xc8: raise SystemExit(f"#{i} {where} {name}: exception handler or unusual flags 0x{f['flags']:02x}")
            if owners[f['offset']] != 1:
                raise SystemExit(f"#{i} {where} {name}: shares its body with {owners[f['offset']] - 1} other function(s)")
            body = hashlib.sha256(b[f['offset']:f['offset'] + f['size']]).hexdigest()
            # Compact (12-byte) headers are pinned whole through the header hex; only expanded ones point to 40 bytes.
            expanded = hashlib.sha256(b[f['header']:f['header'] + 40]).hexdigest() if f['expanded'] else ''
            out.append(f'        Target({i}, "{name}", {f["offset"]}, {f["size"]}, "{b[128 + i * 12:140 + i * 12].hex()}", '
                       f'"{body}", {"true" if promise else "false"}, "{expanded}"),')
        out.append("    )")
    out.append("}")
    return "\n".join(out) + "\n"


def pin(path, write):
    """Returns the pinned version and the files that differ from it (written when write is set)."""
    version, code = tiny_version()
    short = version.split(' ')[0]
    with open(path, 'rb') as f: raw = f.read()
    files = {OUT: render(Bundle(path), raw, version, code)}
    # The version people read: bootstrap.js shows it in Neptune's settings, the README in its install steps.
    with open(BOOTSTRAP, encoding='utf-8', newline='') as f: js = f.read()
    files[BOOTSTRAP] = re.sub(r'const DISCORD_VERSION = "[^"]*";', f'const DISCORD_VERSION = "{short}";', js, count=1)
    with open(README, encoding='utf-8', newline='') as f: md = f.read()
    md = re.sub(r'Discord \*\*\d+\.\d+ - Stable\*\*', f'Discord **{version}**', md)
    files[README] = re.sub(r'original\*\* Discord \d+\.\d+ APKM', f'original** Discord {short} APKM', md)
    changed = []
    for name, text in files.items():
        old = open(name, encoding='utf-8', newline='').read() if os.path.exists(name) else None
        if old == text: continue
        changed.append(os.path.relpath(name, ROOT).replace(os.sep, '/'))
        if write:
            with open(name, 'w', encoding='utf-8', newline='\n') as f: f.write(text)
    return version, changed


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    check = '--check' in sys.argv
    version, changed = pin(args[0] if args else DEFAULT_BUNDLE, write=not check)
    if check:
        if changed: raise SystemExit(f"Not pinned to Discord {version}: {', '.join(changed)} (run scripts/hbc/pin_build.py)")
        print(f"Pinned to Discord {version}")
    else:
        print(f"Discord {version}: " + (f"updated {', '.join(changed)}" if changed else "nothing changed"))


if __name__ == '__main__':
    main()
