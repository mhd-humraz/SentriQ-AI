import 'dart:async';
import 'dart:convert';
import 'dart:io';

// Keep the SDK Material import for compatibility with earlier Flutter releases.
// ignore: deprecated_member_use
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';

const usbPilot = bool.fromEnvironment('USB_PILOT');
const preview = bool.fromEnvironment('OFFLINE_PREVIEW');
void main() => runApp(const CitizenApp());

const demoLabels = {
  'en': [
    'Offline preview · Fictional campus',
    'Show sample drill',
    'Sample meeting point',
    'Demo hall',
    'Demo courtyard'
  ],
  'ml': [
    'ഓഫ്‌ലൈൻ മാതൃക · സാങ്കൽപ്പിക ക്യാമ്പസ്',
    'പരിശീലന മാതൃക കാണുക',
    'മാതൃകാ സംഗമസ്ഥലം',
    'മാതൃകാ ഹാൾ',
    'മാതൃകാ മുറ്റം'
  ],
  'hi': [
    'ऑफ़लाइन नमूना · काल्पनिक परिसर',
    'अभ्यास देखें',
    'नमूना मिलन स्थल',
    'नमूना हॉल',
    'नमूना प्रांगण'
  ],
};

typedef DrillLoader = Future<List<Map<String, dynamic>>> Function(
  double latitude,
  double longitude,
  String language,
);

Future<List<Map<String, dynamic>>> loadDrills(
  double lat,
  double lon,
  String language,
) async {
  const base = String.fromEnvironment('SENTRIQ_API', defaultValue: '');
  final uri = Uri.tryParse(base);
  if (uri == null ||
      !uri.hasAuthority ||
      (uri.scheme != 'https' &&
          !(uri.scheme == 'http' &&
              const bool.fromEnvironment('ALLOW_LOCAL_HTTP') &&
              ['10.0.2.2', '127.0.0.1', 'localhost'].contains(uri.host)))) {
    throw StateError('A trusted HTTPS drill server is required.');
  }
  final client = HttpClient()..connectionTimeout = const Duration(seconds: 8);
  try {
    final request = await client
        .postUrl(uri.resolve('/api/citizen/drills'))
        .timeout(const Duration(seconds: 8));
    request.followRedirects = false;
    request.headers.contentType = ContentType.json;
    request.write(
      jsonEncode({
        'consent': true,
        'lat': lat,
        'lon': lon,
        'language': language,
      }),
    );
    final response = await request.close().timeout(const Duration(seconds: 8));
    if (response.statusCode != 200) throw StateError('Drill feed unavailable.');
    final body = await utf8.decoder
        .bind(response)
        .join()
        .timeout(const Duration(seconds: 8));
    final data = jsonDecode(body) as Map<String, dynamic>;
    if (data['drill_only'] != true) throw StateError('Unexpected feed.');
    return (data['alerts'] as List)
        .cast<Map<String, dynamic>>()
        .where((a) => a['drill'] == true)
        .toList();
  } finally {
    client.close(force: true);
  }
}

class CitizenApp extends StatelessWidget {
  const CitizenApp({super.key, this.loader = loadDrills});
  final DrillLoader loader;
  @override
  Widget build(BuildContext context) => MaterialApp(
        debugShowCheckedModeBanner: false,
        title: 'SentriQ Citizen',
        theme: ThemeData(
          splashFactory: InkRipple.splashFactory,
          colorScheme: ColorScheme.fromSeed(
            seedColor: const Color(0xff42d3b3),
            brightness: Brightness.dark,
          ),
          scaffoldBackgroundColor: const Color(0xff101a24),
          useMaterial3: true,
          inputDecorationTheme: const InputDecorationTheme(
            border: OutlineInputBorder(),
          ),
        ),
        home: DrillScreen(loader: loader),
      );
}

const copy = {
  'en': [
    'Campus drill companion',
    'TEST DRILLS ONLY',
    'Check your zone',
    'Enter coordinates for the drill. We send them only when you check; the app does not save them.',
    'Latitude',
    'Longitude',
    'I agree to share these coordinates for this check.',
    'Check for drills',
    'No matching active test drills. This is not a safety confirmation.',
    'Unable to check drills. Try again.',
    'Enter valid coordinates.',
    'Results expire after 30 seconds. Check again for cancellations.',
    'Clear',
  ],
  'ml': [
    'ക്യാമ്പസ് പരിശീലന സഹായി',
    'പരിശീലനത്തിന് മാത്രം',
    'നിങ്ങളുടെ മേഖല പരിശോധിക്കുക',
    'പരിശീലനത്തിനുള്ള കോർഡിനേറ്റുകൾ നൽകുക. പരിശോധിക്കുമ്പോൾ മാത്രം അവ അയയ്ക്കും; ആപ്പ് അവ സൂക്ഷിക്കില്ല.',
    'അക്ഷാംശം',
    'രേഖാംശം',
    'ഈ പരിശോധനയ്ക്കായി കോർഡിനേറ്റുകൾ പങ്കിടാൻ സമ്മതിക്കുന്നു.',
    'പരിശീലനം പരിശോധിക്കുക',
    'സജീവ പരിശീലന അറിയിപ്പുകളില്ല. ഇത് സുരക്ഷ ഉറപ്പാക്കുന്നില്ല.',
    'പരിശോധിക്കാൻ കഴിഞ്ഞില്ല. വീണ്ടും ശ്രമിക്കുക.',
    'ശരിയായ കോർഡിനേറ്റുകൾ നൽകുക.',
    'ഫലം 30 സെക്കൻഡിൽ മായും. വീണ്ടും പരിശോധിക്കുക.',
    'മായ്ക്കുക',
  ],
  'hi': [
    'कैंपस अभ्यास साथी',
    'केवल परीक्षण अभ्यास',
    'अपना क्षेत्र जाँचें',
    'अभ्यास के निर्देशांक दर्ज करें। केवल जाँच करते समय भेजे जाते हैं; ऐप इन्हें सहेजता नहीं है।',
    'अक्षांश',
    'देशांतर',
    'मैं इस जाँच के लिए निर्देशांक साझा करने की सहमति देता हूँ।',
    'अभ्यास जाँचें',
    'कोई सक्रिय परीक्षण अभ्यास नहीं मिला। यह सुरक्षा की पुष्टि नहीं है।',
    'जाँच नहीं हो सकी। फिर प्रयास करें।',
    'सही निर्देशांक दर्ज करें।',
    'परिणाम 30 सेकंड में हटेंगे। फिर जाँचें।',
    'साफ़ करें',
  ],
};

const locationCopy = {
  'en': [
    'Use device location',
    'Location unavailable. Enter coordinates manually.'
  ],
  'ml': [
    'ഉപകരണത്തിന്റെ സ്ഥാനം ഉപയോഗിക്കുക',
    'സ്ഥാനം ലഭ്യമല്ല. കോർഡിനേറ്റുകൾ നൽകുക.'
  ],
  'hi': ['डिवाइस का स्थान लें', 'स्थान उपलब्ध नहीं है। निर्देशांक दर्ज करें।'],
};

const drillLabels = {
  'en': [
    'Drill notifications',
    'Event-wide updates via Firebase. No coordinates shared.',
    'Notifications unavailable',
    'Reviewed drill route',
    'No approved drill route'
  ],
  'ml': [
    'പരിശീലന അറിയിപ്പുകൾ',
    'Firebase വഴി പരിപാടിയുടെ അറിയിപ്പുകൾ. സ്ഥാനം പങ്കിടില്ല.',
    'അറിയിപ്പുകൾ ലഭ്യമല്ല',
    'പരിശീലന പാത',
    'അംഗീകൃത പാത ലഭ്യമല്ല'
  ],
  'hi': [
    'अभ्यास सूचनाएँ',
    'Firebase के ज़रिए आयोजन के अपडेट। स्थान साझा नहीं होगा।',
    'सूचनाएँ उपलब्ध नहीं हैं',
    'स्वीकृत अभ्यास मार्ग',
    'कोई स्वीकृत मार्ग नहीं'
  ],
};

class DrillScreen extends StatefulWidget {
  const DrillScreen({super.key, required this.loader});
  final DrillLoader loader;
  @override
  State<DrillScreen> createState() => _DrillScreenState();
}

class _DrillScreenState extends State<DrillScreen> {
  static const push = MethodChannel('sentriq/push');
  static const topic = String.fromEnvironment('DRILL_PUSH_TOPIC');
  bool enabled = false, saving = false;
  List<String> get labels => drillLabels[language]!;

  @override
  void initState() {
    super.initState();
    if (topic.isNotEmpty) updatePush(null);
  }

  Future<void> updatePush(bool? value) async {
    setState(() => saving = true);
    bool active = false;
    try {
      active = await push.invokeMethod<bool>(
              value == null ? 'status' : 'configure',
              {'topic': topic, 'enabled': value, 'language': language}) ??
          false;
    } on MissingPluginException {
      active = false;
    } on PlatformException {
      active = false;
    }
    if (!mounted) return;
    setState(() {
      enabled = active;
      saving = false;
    });
    if (value == true && !active) {
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(labels[2])));
    }
  }

  Widget routeCard(Map<String, dynamic> alert) {
    final route = alert['route'];
    final valid = route is Map &&
        route['until'] is num &&
        route['until'] > DateTime.now().millisecondsSinceEpoch / 1000 &&
        route['steps'] is List;
    return Padding(
        padding: const EdgeInsets.fromLTRB(16, 0, 16, 16),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          const Divider(),
          Text(valid ? labels[3] : labels[4],
              style: Theme.of(context).textTheme.titleSmall),
          if (valid)
            for (final step in (route['steps'] as List).asMap().entries)
              Padding(
                  padding: const EdgeInsets.only(top: 10),
                  child: Row(children: [
                    CircleAvatar(
                        radius: 13, child: Text((step.key + 1).toString())),
                    const SizedBox(width: 12),
                    Expanded(child: Text(step.value as String)),
                  ])),
        ]));
  }

  final lat = TextEditingController(), lon = TextEditingController();
  String language = 'en';
  bool consent = false, busy = false, checked = false;
  int generation = 0;
  int? error;
  Timer? timer;
  List<Map<String, dynamic>> alerts = [];
  List<String> get t => copy[language]!;
  void clear() {
    timer?.cancel();
    generation++;
    setState(() {
      alerts = [];
      checked = false;
      error = null;
      busy = false;
    });
  }

  Future<void> locate() async {
    clear();
    final ticket = generation;
    setState(() {
      busy = true;
      consent = false;
    });
    try {
      final point = await const MethodChannel('sentriq/location')
          .invokeListMethod<double>('once')
          .timeout(const Duration(seconds: 22));
      if (!mounted || ticket != generation) return;
      if (point == null || point.length != 2)
        throw StateError('Missing location');
      lat.text = point.first.toStringAsFixed(6);
      lon.text = point.last.toStringAsFixed(6);
      setState(() => busy = false);
    } catch (_) {
      if (mounted && ticket == generation) {
        setState(() {
          busy = false;
          error = 13;
        });
      }
    }
  }

  void showDemo() {
    clear();
    final until = DateTime.now().millisecondsSinceEpoch / 1000 + 30;
    final words = demoLabels[language]!;
    setState(() {
      checked = true;
      alerts = [
        {
          'message': words[2],
          'event': 'Demo',
          'zone': words[3],
          'expires': until,
          'route': {'until': until, 'steps': words.sublist(3)}
        }
      ];
    });
    timer = Timer(const Duration(seconds: 30), clear);
  }

  Future<void> check() async {
    final a = double.tryParse(lat.text.trim()),
        b = double.tryParse(lon.text.trim());
    if (!consent ||
        a == null ||
        b == null ||
        !a.isFinite ||
        !b.isFinite ||
        a.abs() > 90 ||
        b.abs() > 180) {
      setState(() {
        error = 10;
        alerts = [];
        checked = false;
      });
      return;
    }
    timer?.cancel();
    final ticket = ++generation;
    setState(() {
      busy = true;
      checked = false;
      error = null;
      alerts = [];
    });
    try {
      final result = await widget.loader(a, b, language);
      if (!mounted || ticket != generation) return;
      setState(() {
        alerts = result
            .where((row) =>
                row["expires"] is num &&
                (row["expires"] as num) >
                    DateTime.now().millisecondsSinceEpoch / 1000)
            .toList();
        checked = true;
        busy = false;
      });
      timer = Timer.periodic(const Duration(seconds: 1), (_) {
        if (!mounted) return;
        if ((timer?.tick ?? 0) >= 30) {
          clear();
          return;
        }
        final now = DateTime.now().millisecondsSinceEpoch / 1000;
        setState(() {
          alerts.removeWhere((a) => (a['expires'] as num) <= now);
        });
      });
    } catch (_) {
      if (mounted && ticket == generation) {
        setState(() {
          busy = false;
          error = 9;
        });
      }
    }
  }

  @override
  void dispose() {
    timer?.cancel();
    lat.dispose();
    lon.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) => Scaffold(
        appBar: AppBar(
          title: const Text(usbPilot ? 'SentriQ USB' : 'SentriQ',
              style: TextStyle(fontWeight: FontWeight.bold)),
          actions: [
            DropdownButton<String>(
              value: language,
              items: const [
                DropdownMenuItem(value: 'en', child: Text('English')),
                DropdownMenuItem(value: 'ml', child: Text('മലയാളം')),
                DropdownMenuItem(value: 'hi', child: Text('हिन्दी')),
              ],
              onChanged: (v) {
                if (v != null) {
                  clear();
                  setState(() => language = v);
                }
              },
            ),
            const SizedBox(width: 12),
          ],
        ),
        body: SafeArea(
          child: Center(
            child: ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 560),
              child: ListView(
                padding: const EdgeInsets.all(20),
                children: [
                  const Center(
                      child: CircleAvatar(
                          radius: 36,
                          backgroundColor: Color(0xff153b3c),
                          child: Icon(Icons.shield_outlined,
                              size: 40, color: Color(0xff42d3b3)))),
                  if (preview) ...[
                    const SizedBox(height: 16),
                    Text(demoLabels[language]![0],
                        textAlign: TextAlign.center,
                        style: const TextStyle(
                            color: Color(0xff42d3b3),
                            fontWeight: FontWeight.bold)),
                  ],
                  const SizedBox(height: 12),
                  Text(t[0],
                      textAlign: TextAlign.center,
                      style: Theme.of(context).textTheme.headlineSmall),
                  Text(
                    t[1],
                    textAlign: TextAlign.center,
                    style: const TextStyle(
                      color: Color(0xffffbf6a),
                      fontWeight: FontWeight.bold,
                    ),
                  ),
                  const SizedBox(height: 24),
                  if (topic.isNotEmpty)
                    Card(
                        child: SwitchListTile(
                            secondary: const Icon(Icons.notifications_outlined),
                            title: Text(labels[0]),
                            subtitle: Text(labels[1]),
                            value: enabled,
                            onChanged: saving ? null : updatePush)),
                  if (checked) ...[
                    const SizedBox(height: 12),
                    Text(t[11]),
                    if (alerts.isEmpty)
                      Padding(
                          padding: const EdgeInsets.all(16), child: Text(t[8])),
                    for (final alert in alerts)
                      Card(
                        child: Column(children: [
                          ListTile(
                            leading: const Icon(
                              Icons.info_outline,
                              color: Color(0xffffbf6a),
                            ),
                            title: Text(alert['message'] as String),
                            subtitle: Text(
                              '${t[1]}\n${alert['event']} / ${alert['zone']}',
                            ),
                          ),
                          routeCard(alert)
                        ]),
                      ),
                  ],
                  if (preview)
                    FilledButton.icon(
                        onPressed: showDemo,
                        icon: const Icon(Icons.play_arrow),
                        label: Text(demoLabels[language]![1]))
                  else
                    Card(
                      child: Padding(
                        padding: const EdgeInsets.all(18),
                        child: Column(
                          crossAxisAlignment: CrossAxisAlignment.stretch,
                          children: [
                            Text(t[2],
                                style: Theme.of(context).textTheme.titleLarge),
                            const SizedBox(height: 8),
                            Text(t[3]),
                            const SizedBox(height: 18),
                            Row(
                              children: [
                                Expanded(
                                  child: TextField(
                                    controller: lat,
                                    onChanged: (_) {
                                      clear();
                                      setState(() => consent = false);
                                    },
                                    keyboardType:
                                        const TextInputType.numberWithOptions(
                                      signed: true,
                                      decimal: true,
                                    ),
                                    decoration:
                                        InputDecoration(labelText: t[4]),
                                  ),
                                ),
                                const SizedBox(width: 12),
                                Expanded(
                                  child: TextField(
                                    controller: lon,
                                    onChanged: (_) {
                                      clear();
                                      setState(() => consent = false);
                                    },
                                    keyboardType:
                                        const TextInputType.numberWithOptions(
                                      signed: true,
                                      decimal: true,
                                    ),
                                    decoration:
                                        InputDecoration(labelText: t[5]),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 12),
                            if (!usbPilot)
                              OutlinedButton.icon(
                                icon: const Icon(Icons.my_location),
                                onPressed: busy ? null : locate,
                                label: Text(locationCopy[language]!.first),
                              ),
                            CheckboxListTile(
                              contentPadding: EdgeInsets.zero,
                              value: consent,
                              title: Text(t[6]),
                              onChanged: (v) {
                                clear();
                                setState(() => consent = v ?? false);
                              },
                            ),
                            FilledButton.icon(
                              onPressed: consent && !busy ? check : null,
                              icon: busy
                                  ? const SizedBox(
                                      width: 18,
                                      height: 18,
                                      child: CircularProgressIndicator(
                                        strokeWidth: 2,
                                      ),
                                    )
                                  : const Icon(Icons.location_searching),
                              label: Text(t[7]),
                            ),
                            TextButton(
                              onPressed: () {
                                clear();
                                lat.clear();
                                lon.clear();
                                setState(() => consent = false);
                              },
                              child: Text(t[12]),
                            ),
                            if (error != null)
                              Text(
                                error == 13
                                    ? locationCopy[language]!.last
                                    : t[error!],
                                style: TextStyle(
                                  color: Theme.of(context).colorScheme.error,
                                ),
                              ),
                          ],
                        ),
                      ),
                    ),
                ],
              ),
            ),
          ),
        ),
      );
}
