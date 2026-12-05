import 'package:flutter/material.dart';

import '../../campus/domain/labels.dart';
import '../application/photo_search_controller.dart';
import '../data/photo_api.dart';
import '../data/photo_source.dart';
import '../domain/photo_result.dart';

class PhotoSearchScreen extends StatefulWidget {
  final PhotoSearchController? controller;
  final PhotoApi? api;

  /// Campus activo del mapa; un candidato de otra zona ofrece cambiar de campus.
  final String? activeZoneCode;

  /// Nombre del campus por código (null si el catálogo no lo conoce).
  final String? Function(String code)? zoneNameOf;
  const PhotoSearchScreen({
    super.key,
    this.controller,
    this.api,
    this.activeZoneCode,
    this.zoneNameOf,
  });

  @override
  State<PhotoSearchScreen> createState() => _PhotoSearchScreenState();
}

class _PhotoSearchScreenState extends State<PhotoSearchScreen> {
  late final PhotoSearchController _controller;
  final GalleryPhotoSource _photoSource = GalleryPhotoSource();
  bool _visualResult = false;

  @override
  void initState() {
    super.initState();
    if (widget.controller case final injected?) {
      _controller = injected;
    } else {
      _controller = PhotoSearchController(
        pickPhoto: _photoSource.pick,
        analyzePhoto: (widget.api ?? PhotoApi()).analyze,
      )..select(recover: _photoSource.recover);
    }
  }

  @override
  void dispose() {
    if (widget.controller == null) _controller.dispose();
    super.dispose();
  }

  Future<void> _analyzeVisual() async {
    final consent = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: const Text('Enviar fotografía para análisis'),
        content: const Text(
          'Tu fotografía se enviará para su análisis. ¿Deseas continuar? '
          'El análisis lo realiza un tercero. También se enviarán imágenes de referencia del proyecto. '
          'El resultado es experimental, puede equivocarse y genera costos.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(context, false),
            child: const Text('Cancelar'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(context, true),
            child: const Text('Aceptar y analizar'),
          ),
        ],
      ),
    );
    if (consent != true || !mounted) return;
    setState(() => _visualResult = true);
    await _controller.analyze(using: (widget.api ?? PhotoApi()).analyzeVisual);
  }

  @override
  Widget build(BuildContext context) => Scaffold(
    appBar: AppBar(title: const Text('Buscar por foto')),
    body: ListenableBuilder(
      listenable: _controller,
      builder: (context, _) => ListView(
        padding: const EdgeInsets.all(16),
        children: [
          const Text(
            'Usa una fotografía de un cartel con texto legible. El análisis no usa tu ubicación.',
          ),
          const SizedBox(height: 12),
          OutlinedButton.icon(
            onPressed: _controller.picking ? null : () => _controller.select(),
            icon: const Icon(Icons.photo_library_outlined),
            label: Text(
              _controller.photo == null
                  ? 'Elegir fotografía'
                  : 'Cambiar fotografía',
            ),
          ),
          OutlinedButton.icon(
            onPressed: _controller.picking
                ? null
                : () => _controller.select(recover: _photoSource.capture),
            icon: const Icon(Icons.camera_alt_outlined),
            label: const Text('Tomar fotografía'),
          ),
          if (_controller.photo case final bytes?) ...[
            const SizedBox(height: 8),
            Image.memory(
              bytes,
              key: const ValueKey('photo-preview'),
              semanticLabel: 'Vista previa de la fotografía',
              height: MediaQuery.sizeOf(context).height < 640 ? 136 : 200,
              fit: BoxFit.contain,
              cacheWidth: 900,
              errorBuilder: (_, _, _) =>
                  const Text('No se pudo mostrar la vista previa.'),
            ),
            const SizedBox(height: 8),
            FilledButton(
              onPressed: _controller.analyzing || _controller.picking
                  ? null
                  : () {
                      setState(() => _visualResult = false);
                      _controller.analyze();
                    },
              child: Text(
                _controller.analyzing
                    ? 'Analizando fotografía…'
                    : _controller.analysisFailed
                    ? 'Reintentar'
                    : 'Analizar fotografía',
              ),
            ),
            OutlinedButton(
              onPressed: _controller.analyzing || _controller.picking
                  ? null
                  : _analyzeVisual,
              child: const Text('Identificar módulo (experimental)'),
            ),
          ],
          if (_controller.analyzing)
            const LinearProgressIndicator(
              semanticsLabel: 'Analizando fotografía',
            ),
          if (_controller.error case final message?)
            Padding(
              padding: const EdgeInsets.symmetric(vertical: 12),
              child: Semantics(
                liveRegion: true,
                child: Text(
                  message,
                  style: TextStyle(color: Theme.of(context).colorScheme.error),
                ),
              ),
            ),
          if (_controller.result case final result?) ...[
            const SizedBox(height: 16),
            Text(switch (result.status) {
              PhotoStatus.match => 'Posible coincidencia en el catálogo',
              PhotoStatus.ambiguous =>
                'No hay una identificación única. Revisa las alternativas.',
              PhotoStatus.insufficient =>
                'No fue posible identificar el lugar.',
              PhotoStatus.unlocated => 'Coincidencia sin ubicación registrada',
            }, style: Theme.of(context).textTheme.titleMedium),
            if (result.status == PhotoStatus.insufficient && !_visualResult)
              const Text(
                'Prueba con otra foto en la que se lea el nombre o número del módulo.',
              ),
            for (final warning in result.warnings) Text(warning),
            for (final candidate in result.candidates)
              _candidate(context, candidate),
          ],
        ],
      ),
    ),
  );

  String? _campusName(String? code) =>
      code == null ? null : widget.zoneNameOf?.call(code) ?? code;

  Widget _candidate(BuildContext context, PhotoCandidate candidate) {
    final zone = candidate.zone;
    final campus = _campusName(zone);
    // Cambiar de campus es explícito: nunca se dibuja un elemento ajeno al campus activo
    final otherCampus =
        widget.zoneNameOf != null &&
        zone != null &&
        zone != widget.activeZoneCode;
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(12),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(
              displayLabel(
                candidate.name,
                candidate.category,
                candidate.elementCode ?? '',
              ),
              style: Theme.of(context).textTheme.titleMedium,
            ),
            Text([candidate.category, ?campus].join(' · ')),
            Text('Evidencia: ${candidate.evidence}'),
            Text(
              '${candidate.source} · ${candidate.verificationStatus == 'VERIFICADO' ? 'Verificado' : 'Sin verificar en campo'}',
            ),
            if (candidate.attribution.isNotEmpty) Text(candidate.attribution),
            if (candidate.located)
              TextButton.icon(
                onPressed: () => Navigator.of(context).pop(candidate),
                icon: const Icon(Icons.place_outlined),
                label: Text(
                  !otherCampus
                      ? 'Ver en el mapa'
                      : widget.activeZoneCode == null
                      ? 'Ver en $campus'
                      : 'Cambiar a $campus y ver',
                ),
              )
            else
              const Text('Sin ubicación registrada.'),
          ],
        ),
      ),
    );
  }
}
