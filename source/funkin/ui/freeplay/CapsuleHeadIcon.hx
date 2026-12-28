package funkin.ui.freeplay;

import flixel.FlxSprite;
import funkin.data.character.CharacterData.CharacterDataParser;

/**
 * Icon shown on a Freeplay capsule.
 *
 * Uses the character's in-game health bar head icon (first frame), so mods
 * without the vanilla `freeplay/icons` pixel icon set still show a head icon
 * for each song/level.
 */
@:nullSafety
class CapsuleHeadIcon extends FlxSprite
{
  public var char(default, null):String = '';

  static final DISPLAY_SIZE:Int = 90;

  public function new(x:Float, y:Float)
  {
    super(x, y);
    this.makeGraphic(32, 32, 0x00000000);
    this.antialiasing = true;
    this.active = false;
  }

  public function setCharacter(char:String):Void
  {
    if (this.char == char) return;

    if (char == null || char == '')
    {
      clear();
      return;
    }

    var charData = CharacterDataParser.fetchCharacterData(char);
    var iconId:String = charData?.healthIcon?.id ?? char;
    var iconPath:String = 'icons/icon-${iconId}';
    var hasPng:Bool = Assets.exists(Paths.image(iconPath));
    var hasXml:Bool = Assets.exists(Paths.file('images/${iconPath}.xml'));

    if (!hasPng && !hasXml)
    {
      trace(' WARNING '.warning() + ' Character ${char} has no health icon.');
      clear();
      return;
    }

    this.char = char;
    this.visible = true;

    if (hasXml)
    {
      frames = Paths.getSparrowAtlas(iconPath);
      animation.add('idle', [0], 0, false);
    }
    else
    {
      loadGraphic(Paths.image(iconPath), true, 150, 150);
      animation.add('idle', [0], 0, false);
    }

    animation.play('idle');
    antialiasing = true;
    setGraphicSize(DISPLAY_SIZE, DISPLAY_SIZE);
    updateHitbox();
  }

  function clear():Void
  {
    char = '';
    visible = false;
    makeGraphic(32, 32, 0x00000000);
  }
}
